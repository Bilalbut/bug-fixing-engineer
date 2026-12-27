"""Experiments with the real model. Do not run them while bugs are being scored.

py -m labs.model_labs facts       settings of the model, and the size of its KV cache
py -m labs.model_labs cache       what the KV cache saves
py -m labs.model_labs sampling    how temperature changes the number of different fixes
py -m labs.model_labs retrieval   which search finds the broken function (all 25 bugs)
py -m labs.model_labs context     token use, read from the traces of the scored runs
"""

import difflib
import sys
import uuid

from bugfix import agent, bugset, llm, prompts, search
from bugfix.context import COMPACT_ABOVE, NEVER_ABOVE
from bugfix.sandbox import run_tests
from bugfix.score import RESULTS
from bugfix.trace import ROOT, Trace, read_trace
from labs.hnsw import save

SAMPLING_BUG = "tune-library-late-fine"
SAMPLING_FILES = ("library/fines.py", "library/dates.py")
SAMPLES = 6
FIXED_LINES = 20
SAME_AMOUNT = 40  # lines of code, for a fair comparison of small and large pieces


# --- facts -----------------------------------------------------------------

def facts():
    """The KV cache stores a key and a value for each token, layer and head."""
    info = llm.post("/api/show", {"model": llm.MODEL})
    model = {k.split(".", 1)[-1]: v for k, v in info["model_info"].items() if not isinstance(v, list)}
    layers = model["block_count"]
    # Every fourth layer is normal attention. The others keep a fixed-size summary.
    attention_layers = layers // model.get("full_attention_interval", 1)
    size = model["attention.head_count_kv"] * model["attention.key_length"]
    per_token = attention_layers * size * 2 * 2  # key and value, two bytes each
    result = {
        "model": llm.MODEL, "quantization": info["details"]["quantization_level"],
        "parameters": info["details"]["parameter_size"], "layers": layers,
        "attention_layers": attention_layers, "trained_context": model["context_length"],
        "used_context": llm.CONTEXT_TOKENS, "rope_base": model.get("rope.freq_base"),
        "rope_dimensions": model.get("rope.dimension_count"),
        "kv_bytes_per_token": per_token,
        "kv_mb_at_used_context": round(per_token * llm.CONTEXT_TOKENS / 2**20, 1),
        "kv_mb_if_all_layers": round(per_token * layers / attention_layers * llm.CONTEXT_TOKENS / 2**20, 1),
        "compact_above": COMPACT_ABOVE, "never_above": NEVER_ABOVE,
        "embed_model": llm.EMBED_MODEL,
    }
    save("facts", result)
    return result


# --- KV cache ----------------------------------------------------------------

def cache():
    """The same long prompt four times. Only the start of the text decides."""
    code = "\n\n".join(bugset.package_files("shop").values()) + "\n\n" + \
        "\n\n".join(bugset.package_files("courier").values())
    code = code[:14_000]
    schema = prompts.form(answer=prompts.TEXT)
    # A new random number at the start makes sure that nothing is cached yet.
    start = f"Session {uuid.uuid4().hex}. Answer in five words."
    messages = [{"role": "system", "content": start},
                {"role": "user", "content": code + "\n\nWhat is this code about?"}]
    rows = []

    def ask(name, messages):
        reply = llm.chat(messages, schema, 0, 1, 40)
        rows.append({"name": name, "tokens_in": reply.tokens_in, "cached": reply.cached,
                     "read_ms": reply.read_ms})
        return reply

    llm.chat([{"role": "user", "content": "hi"}], schema, 0, 1, 10)  # load the model first
    reply = ask("first time", messages)
    ask("same text again", messages)
    longer = messages + [{"role": "assistant", "content": reply.text},
                         {"role": "user", "content": "Which part handles money?"}]
    ask("one turn added at the end", longer)
    changed = [{"role": "system", "content": start.replace("Session", "Meeting")}] + longer[1:]
    ask("first word changed", changed)
    save("cache", {"calls": rows})
    return rows


# --- sampling ------------------------------------------------------------------

def sampling():
    """Ask for the same edit many times. Count different edits and good ones."""
    folder = ROOT / "var" / "labs" / "sampling"
    task = bugset.load_task(SAMPLING_BUG, folder)
    trace = Trace(ROOT / "var" / "labs" / "sampling.jsonl", "sampling")
    rows = []
    for temperature in (agent.NORMAL_TEMPERATURE, *agent.EXTRA_TEMPERATURES):
        answers, good, usable = set(), 0, 0
        for number in range(SAMPLES):
            worker = agent.Agent(task, agent.SETUPS["A1"], trace, llm.chat, run_tests)
            worker.workspace.restore(bugset.broken_files(bugset.read_bug(SAMPLING_BUG)))
            messages = question(worker)
            reply = llm.chat(messages, prompts.action_schema(["edit"]), temperature, 1000 + number, 600)
            if reply.data is None:  # the answer was too long and got cut off
                continue
            answers.add(agent.edit_key(reply))
            if not worker.workspace.apply(reply.data).ok:
                continue
            usable += 1
            good += worker.is_fixed(worker.test("TEST"))
        rows.append({"temperature": temperature, "samples": SAMPLES, "usable": usable,
                     "different": len(answers), "tests_pass": good})
        print(rows[-1], flush=True)
    trace.close()
    save("sampling", {"bug": SAMPLING_BUG, "rows": rows})
    return rows


def question(worker):
    """The seed message plus the two files that matter, so a good edit is possible."""
    if not hasattr(question, "messages"):
        worker.reproduce()
        worker.seed()
        text = "\n".join(worker.read_file({"path": path, "start": 1, "end": 80}) for path in SAMPLING_FILES)
        question.messages = worker.context.messages() + [{"role": "user", "content": text}]
    return question.messages


# --- retrieval -------------------------------------------------------------------

def chunks_by_lines(path, text):
    """The simple way to cut: every 20 lines, also in the middle of a function."""
    lines = text.splitlines()
    return [search.Chunk(path, f"lines {at + 1}", at + 1, "\n".join(lines[at:at + FIXED_LINES]))
            for at in range(0, len(lines), FIXED_LINES)]


def broken_places(bug):
    """Return (path, line number) of each place where the bug was put in."""
    good, bad = bugset.package_files(bug["package"]), bugset.broken_files(bug)
    places = []
    for path in bug["cause_files"]:
        before, after = good[path].splitlines(), bad[path].splitlines()
        for kind, _, _, start, end in difflib.SequenceMatcher(None, before, after).get_opcodes():
            if kind == "equal":
                continue
            if kind == "delete":  # nothing is left there, so point at the line before it
                places.append((path, max(start, 1)))
            elif not all(line.startswith("#") or not line for line in after[start:end]):
                places.append((path, start + 1))  # trap comments are not the bug
    return places


def is_hit(chunks, places):
    return any(c.path == path and c.name != "(top of file)"
               and c.start <= line < c.start + len(c.text.splitlines())
               for c in chunks for path, line in places)


def first_lines(chunks, limit):
    """Take results until this many lines are shown. The last one can be cut."""
    taken = []
    for chunk in chunks:
        lines = chunk.text.splitlines()[:limit]
        if lines:
            taken.append(search.Chunk(chunk.path, chunk.name, chunk.start, "\n".join(lines)))
        limit -= len(lines)
    return taken


def retrieval(bug_ids=None):
    """Search with the words of the user. Is the broken place in the first five?"""
    bug_ids = bug_ids or bugset.bug_ids()
    rows = []
    for cut, chunker in (("functions", search.chunks_by_function), ("lines", chunks_by_lines)):
        for mode in ("words", "vectors", "hybrid"):
            hits, fair_hits, lines = 0, 0, 0
            for bug_id in bug_ids:
                bug = bugset.read_bug(bug_id)
                index = search.Index(bugset.broken_files(bug), chunker)
                ranked = index.search(bug["issue"], len(index.chunks), mode)
                places = broken_places(bug)
                hits += is_hit(ranked[:5], places)
                lines += sum(len(c.text.splitlines()) for c in ranked[:5])
                fair_hits += is_hit(first_lines(ranked, SAME_AMOUNT), places)
            rows.append({"cut": cut, "mode": mode, "hits": hits, "total": len(bug_ids),
                         "lines_shown": round(lines / len(bug_ids)), "hits_same_amount": fair_hits})
            print(rows[-1], flush=True)
    save("retrieval", {"rows": rows, "k": 5, "fixed_lines": FIXED_LINES, "same_amount": SAME_AMOUNT})
    return rows


# --- context -----------------------------------------------------------------------

def context(traces=None):
    """Which runs used the most context, and what compaction saved."""
    runs, compactions = [], []
    for path in sorted((traces or RESULTS / "traces").glob("*.jsonl")):
        events = read_trace(path)
        calls = [e["data"] for e in events if e["type"] == "llm"]
        if not calls:
            continue
        runs.append({"run": path.stem, "calls": len(calls), "largest": max(c["tokens_in"] for c in calls)})
        for number, event in enumerate(events):
            if event["type"] == "compact":
                later = next((e["data"] for e in events[number:] if e["type"] == "llm"), None)
                earlier = [e["data"] for e in events[:number] if e["type"] == "llm"][-1]
                if later:
                    compactions.append({"run": path.stem, "before": earlier["tokens_in"],
                                        "after": later["tokens_in"], "cached_after": later["cached"]})
    runs.sort(key=lambda r: -r["largest"])
    result = {"runs": len(runs), "largest": runs[:5], "compactions": compactions}
    save("context", result)
    return result


if __name__ == "__main__":
    commands = {"facts": facts, "cache": cache, "sampling": sampling,
                "retrieval": retrieval, "context": context}
    if len(sys.argv) != 2 or sys.argv[1] not in commands:
        sys.exit(__doc__)
    print(commands[sys.argv[1]]())
