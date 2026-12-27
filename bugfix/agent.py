"""The agent. Code decides the stages and limits, the model decides what to do in them.

REPRODUCE -> SEED -> (SEARCH) -> (DIAGNOSE) -> ACT -> TEST -> (UNDO + REFLECT) -> ACT ... -> FINISH
"""

import json
import re
import time
from dataclasses import dataclass, field

from bugfix import llm, prompts, sandbox
from bugfix.bugset import VISIBLE, test_names
from bugfix.context import Context
from bugfix.search import HIT_LINES, Index
from bugfix.workspace import Refused, Workspace

TOKENS_PER_CALL = 600
SMALLEST_ANSWER = 60  # with fewer tokens left, no useful answer fits
NORMAL_TEMPERATURE = 0.2
EXTRA_TEMPERATURES = (0.7, 1.0)
MAX_EXTRA_ROUNDS = 2
MAX_INVALID = 3
GIVE_UP_AFTER = 4


@dataclass(frozen=True)
class Config:
    name: str
    max_calls: int = 12
    max_tokens: int = 2400
    max_seconds: int = 90
    search: bool = False
    reflect: bool = False
    best_of_three: bool = False


SETUPS = {
    "A0": Config("A0", max_calls=1, max_tokens=600),
    "A1": Config("A1"),
    "A2": Config("A2", search=True),
    "A3": Config("A3", search=True, reflect=True),
    "A4": Config("A4", search=True, reflect=True, best_of_three=True),
}


@dataclass
class RunResult:
    status: str
    visible_ok: bool
    files: dict
    diff: str
    calls: int = 0
    tokens_in: int = 0
    cached: int = 0
    tokens_out: int = 0
    invalid: int = 0
    undos: int = 0
    edits: int = 0
    searches: int = 0
    compactions: int = 0
    extra_rounds: int = 0
    seconds: float = 0.0


class Stop(Exception):
    """Ends the run. The text is the reason."""


@dataclass
class Attempt:
    """One edit and what the tests said about it."""

    text: str  # the raw answer of the model
    key: str  # the edit itself, to notice when it is tried again
    files: dict
    diff: str
    test: object
    ok: bool


@dataclass
class Memory:
    """What the summary needs when the history gets too long."""

    reads: list = field(default_factory=list)
    attempts: list = field(default_factory=list)
    notes: list = field(default_factory=list)
    last_output: str = ""


def run(task, config, trace, chat=llm.chat, run_tests=sandbox.run_tests):
    """Work on one bug until it is fixed or a limit is reached."""
    return Agent(task, config, trace, chat, run_tests).run()


class Agent:
    def __init__(self, task, config, trace, chat, run_tests):
        self.task, self.config, self.trace = task, config, trace
        self.chat, self.run_tests = chat, run_tests
        self.workspace = Workspace(task.folder)
        self.wanted = test_names(self.workspace.tests[VISIBLE])
        self.result = RunResult("", False, {}, "")
        self.memory = Memory()
        self.context = None
        self.last_test = None  # always describes the files as they are now
        self.failed_edits = set()
        self.shown = {}  # {file: (its text, lines the model has already seen)}
        self.invalid_in_a_row = 0
        self.edit_failed_once = False
        self.reading_blocked = False
        self.started = time.perf_counter()

    # --- the stages ----------------------------------------------------

    def run(self):
        self.trace.write("START", "start", setup=self.config.name, model=llm.MODEL,
                         issue=self.task.issue, files=list(self.workspace.files))
        try:
            self.reproduce()
            self.seed()
            if self.config.search:
                self.first_search()
            if self.config.reflect:
                self.diagnose()
            while True:
                self.act()
        except Stop as stop:
            return self.finish(str(stop))

    def reproduce(self):
        """No failing test means no bug to work on."""
        self.last_test = self.test("REPRODUCE")
        if self.is_fixed(self.last_test):
            raise Stop("not_reproduced")

    def seed(self):
        """Give every setup the same first message."""
        test_text = self.workspace.tests[VISIBLE]
        text = prompts.seed_text(self.task.issue, self.workspace.files, VISIBLE, test_text,
                                 self.last_test.output, self.first_files(test_text))
        self.context = Context(prompts.system_text(self.config), text)
        self.trace.write("SEED", "seed", text=text)
        self.shown = self.files_in_seed()

    def files_in_seed(self):
        """The first message already shows some files completely."""
        seed = self.context.messages()[1]["content"]
        return {name: (source, set(range(1, len(source.splitlines()) + 1)))
                for name, source in self.workspace.original.items() if f'<file path="{name}">' in seed}

    def first_files(self, test_text):
        """Files in the traceback come first, then files that the test imports."""
        in_traceback = re.findall(r"^(\S+\.py):\d+", self.last_test.output, re.MULTILINE)
        imported = [m.replace(".", "/") + ".py"
                    for m in re.findall(r"^from ([\w.]+) import", test_text, re.MULTILINE)]
        # The last file in a traceback is where it crashed, so it goes first.
        names = in_traceback[::-1] + imported
        return [n for n in dict.fromkeys(names) if n in self.workspace.files]

    def first_search(self):
        """Search with the words of the user. The model often forgets to search by itself."""
        text = self.search_code(self.task.issue)
        self.trace.write("SEARCH", "search", query=self.task.issue, text=text)
        self.context.append("user", f"{prompts.FIRST_SEARCH}\n{text}")

    def diagnose(self):
        self.context.append("user", prompts.ASK_DIAGNOSIS)
        self.write_note("DIAGNOSE", "diagnosis", prompts.DIAGNOSIS_FORM)
        self.context.append("user", prompts.ASK_ACTION)

    def act(self):
        """One turn: the model picks an action and our code carries it out."""
        schema = prompts.action_schema(self.offered_actions())
        self.reading_blocked = False
        reply = self.ask("ACT", schema, NORMAL_TEMPERATURE)
        problem = prompts.check_form(reply.data, schema)
        if problem:
            self.reject(reply, problem)
            return
        self.trace.write("ACT", "action", **reply.data)
        name = reply.data["action"]
        if name in ("edit", "replace_function"):
            self.do_edit(reply)
        elif name == "give_up":
            raise Stop("gave_up")
        else:
            self.do_look(reply)

    def finish(self, reason):
        result = self.result
        result.status = reason
        result.visible_ok = self.is_fixed(self.last_test)
        result.files = dict(self.workspace.files)
        result.diff = self.workspace.diff()
        result.seconds = round(time.perf_counter() - self.started, 1)
        data = {k: v for k, v in vars(result).items() if k != "files"}
        self.trace.write("FINISH", "end", **data)
        return result

    # --- talking to the model ------------------------------------------

    def calls_left(self):
        return self.config.max_calls - self.result.calls

    def offered_actions(self):
        if self.config.max_calls == 1:
            return ["edit"]
        names = ["edit"]
        if not self.reading_blocked:
            names.append("read_file")
        if self.config.search:
            names.append("search_code")
        if self.edit_failed_once:
            names.append("replace_function")
        if self.result.calls >= GIVE_UP_AFTER:
            names.append("give_up")
        return names

    def ask(self, stage, schema, temperature):
        """Send the context to the model, but only inside all limits."""
        tokens_left = self.config.max_tokens - self.result.tokens_out
        if self.calls_left() <= 0 or tokens_left < SMALLEST_ANSWER:
            raise Stop("budget")
        if time.perf_counter() - self.started > self.config.max_seconds:
            raise Stop("timeout")
        if self.context.needs_compaction():
            self.compact()
        if self.context.is_full():
            raise Stop("context_full")
        reply = self.chat(self.context.messages(), schema, temperature,
                          seed=100 + self.result.calls, max_tokens=min(TOKENS_PER_CALL, tokens_left))
        self.context.learn_size(reply.tokens_in)
        self.result.calls += 1
        self.result.tokens_in += reply.tokens_in
        self.result.cached += reply.cached
        self.result.tokens_out += reply.tokens_out
        self.trace.write(stage, "llm", tokens_in=reply.tokens_in, cached=reply.cached,
                         tokens_out=reply.tokens_out, ms=reply.ms, read_ms=reply.read_ms,
                         temperature=temperature, parts=self.context.parts())
        return reply

    def compact(self):
        before = self.context.tokens()
        memory = self.memory
        self.context.compact(prompts.summary_text(
            memory.reads, memory.attempts, memory.notes, self.workspace.diff(), memory.last_output))
        self.result.compactions += 1
        self.shown = self.files_in_seed()  # the summary does not hold other code
        self.trace.write("ACT", "compact", tokens_before=before, tokens_after=self.context.tokens())

    def answer(self, reply, text):
        """Add the model's answer and our reaction to the end of the history."""
        self.context.append("assistant", reply.text)
        self.context.append("user", text)

    def write_note(self, stage, type_, schema):
        reply = self.ask(stage, schema, NORMAL_TEMPERATURE)
        self.context.append("assistant", reply.text)
        problem = prompts.check_form(reply.data, schema)
        if problem:
            self.result.invalid += 1
            self.trace.write(stage, type_, problem=problem)
            return
        self.memory.notes.append(reply.text)
        self.trace.write(stage, type_, **reply.data)

    def reject(self, reply, problem):
        self.result.invalid += 1
        self.invalid_in_a_row += 1
        self.trace.write("ACT", "tool_result", ok=False, text=problem)
        self.answer(reply, f"Not done: {problem}")
        if self.invalid_in_a_row >= MAX_INVALID:
            raise Stop("stuck")

    # --- looking at code -----------------------------------------------

    def do_look(self, reply):
        try:
            if reply.data["action"] == "read_file":
                text = self.read_file(reply.data)
            else:
                text = self.search_code(reply.data["query"])
        except Refused as error:
            self.reject(reply, str(error))
            return
        self.invalid_in_a_row = 0
        self.trace.write("ACT", "tool_result", ok=True, text=text)
        self.answer(reply, text)

    def read_file(self, data):
        name, start, end, text = self.workspace.read(data["path"], data["start"], data["end"])
        self.refuse_repeated_read(name, set(range(start, end + 1)))
        self.memory.reads.append(f"{name} {start}-{end}")
        total = len(self.workspace.files[name].splitlines())
        return prompts.wrap("file", text, path=name, lines=f"{start}-{end} of {total}")

    def refuse_repeated_read(self, name, lines):
        """The model tends to read the same file for ever, so tell it to move on."""
        source = self.workspace.files[name]
        old_source, seen = self.shown.get(name, ("", set()))
        if old_source != source:
            seen = set()  # the file has changed, so looking again makes sense
        if lines <= seen:
            self.reading_blocked = True  # for one turn, reading is not even offered
            raise Refused(f"you already have these lines of {name} and they did not change. "
                          "Edit the code now, or look at something new")
        self.shown[name] = (source, seen | lines)

    def search_code(self, query):
        if not query.strip():
            raise Refused("the query is empty")
        self.result.searches += 1
        hits = Index(self.workspace.files).search(query, k=5)
        self.memory.reads.append(f"search '{query[:60]}'")
        blocks = []
        for hit in hits:
            lines = hit.text.splitlines()
            more = f"\n[{len(lines) - HIT_LINES} more lines]" if len(lines) > HIT_LINES else ""
            text = "\n".join(lines[:HIT_LINES]) + more
            blocks.append(prompts.wrap("file", text, path=hit.path, name=hit.name, line=hit.start))
        return "\n".join(blocks) or "Nothing found."

    # --- editing and testing -------------------------------------------

    def test(self, stage):
        result = self.run_tests(self.workspace.test_folder(), VISIBLE)
        self.trace.write(stage, "test", passed=list(result.passed_ids), failed=list(result.failed_ids),
                         timed_out=result.timed_out, output=prompts.shorten(result.output, 1500))
        return result

    def is_fixed(self, test):
        return test is not None and test.all_passed(self.wanted)

    def do_edit(self, reply):
        if edit_key(reply) in self.failed_edits:
            self.reject(reply, "you already tried exactly this edit and it did not help")
            return
        before = (self.workspace.snapshot(), self.last_test)
        attempt, problem = self.try_edit(reply)
        if attempt is None:
            self.edit_failed_once = True
            self.reject(reply, problem)
            return
        self.invalid_in_a_row = 0
        if not attempt.ok and self.may_sample_more():
            attempt = self.best_of_three(attempt, before[0])
        if attempt.ok:
            raise Stop("visible_pass")
        self.after_failure(attempt, before)

    def try_edit(self, reply):
        """Apply one edit and test it. Return (attempt, None) or (None, problem)."""
        change = self.workspace.apply(reply.data)
        self.trace.write("ACT", "edit", ok=change.ok, how=change.how, text=change.message)
        if not change.ok:
            return None, change.message
        self.result.edits += 1
        self.last_test = self.test("TEST")
        ok = self.is_fixed(self.last_test)
        if not ok:
            self.failed_edits.add(edit_key(reply))
        return Attempt(reply.text, edit_key(reply), self.workspace.snapshot(),
                       self.workspace.diff(), self.last_test, ok), None

    def after_failure(self, attempt, before):
        """Show the result. With reflection on, also undo an edit that did not help."""
        files_before, test_before = before
        output = prompts.test_message(attempt.test)
        self.memory.last_output = output
        # A bug can need two edits, so an edit that makes more tests pass stays.
        progress = set(attempt.test.passed_ids) > set(test_before.passed_ids)
        undo = self.config.reflect and not progress
        self.memory.attempts.append(attempt.diff + ("\nThis was undone." if undo else "\nThis stays."))
        self.context.append("assistant", attempt.text)
        note = "Your edit stays in place, but not all tests pass."
        if undo:
            self.workspace.restore(files_before)
            self.last_test = test_before
            self.result.undos += 1
            self.trace.write("TEST", "undo", reason="no more tests pass than before")
            note = "Your edit did not help, so it was undone. The files are as they were before it."
        if self.config.reflect and self.calls_left() >= 2:
            self.context.append("user", f"{note}\n{output}\n{prompts.ASK_REFLECTION}")
            self.write_note("REFLECT", "reflect", prompts.REFLECTION_FORM)
            self.context.append("user", prompts.ASK_ACTION)
        else:
            self.context.append("user", f"{note}\n{output}\n{prompts.ASK_ACTION}")

    # --- best of three -------------------------------------------------

    def may_sample_more(self):
        return (self.config.best_of_three and self.result.extra_rounds < MAX_EXTRA_ROUNDS
                and self.calls_left() >= 3)

    def best_of_three(self, first, files_before):
        """Ask the same question twice more, a bit more randomly. The tests choose."""
        self.result.extra_rounds += 1
        attempts = [first]
        names = [n for n in self.offered_actions() if n in ("edit", "replace_function")]
        schema = prompts.action_schema(names)
        try:
            for temperature in EXTRA_TEMPERATURES:
                self.workspace.restore(files_before)
                attempt = self.sample(schema, temperature)
                if attempt is not None:
                    attempts.append(attempt)
                    if attempt.ok:
                        break
        except Stop:
            pass  # out of budget: choose from what we have
        best = max(attempts, key=lambda a: (a.ok, len(a.test.passed_ids), -len(a.diff)))
        self.workspace.restore(best.files)
        self.last_test = best.test
        self.trace.write("TEST", "candidates", chosen=attempts.index(best),
                         passed=[len(a.test.passed_ids) for a in attempts],
                         diffs=[a.diff for a in attempts])
        return best

    def sample(self, schema, temperature):
        reply = self.ask("ACT", schema, temperature)
        if prompts.check_form(reply.data, schema) or edit_key(reply) in self.failed_edits:
            self.trace.write("ACT", "tool_result", ok=False, text="this sample is broken or a repeat")
            return None
        self.trace.write("ACT", "action", **reply.data)
        attempt, _ = self.try_edit(reply)
        return attempt


def edit_key(reply):
    """The edit without the thought, so the same edit is noticed again."""
    return json.dumps({k: v for k, v in reply.data.items() if k != "thought"}, sort_keys=True)
