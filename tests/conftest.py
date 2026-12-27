import json

import numpy as np
import pytest

from bugfix import bugset, llm, search
from bugfix.llm import Reply
from bugfix.sandbox import TestResult
from bugfix.trace import Trace, read_trace


@pytest.fixture(autouse=True)
def fake_embeddings(monkeypatch):
    """Fake numbers instead of the real embedding model, and never saved to disk."""
    def vectors(texts):
        return np.array([np.random.default_rng(len(text)).normal(size=8) for text in texts])

    monkeypatch.setattr(search, "embed_saved", vectors)
    monkeypatch.setattr(llm, "embed", vectors)


@pytest.fixture
def task(tmp_path):
    """A fresh broken project."""
    return bugset.load_task("tune-courier-full-van", tmp_path / "work")


class FakeModel:
    """Plays back a list of answers and remembers what it was asked."""

    def __init__(self, answers, tokens_out=50, tokens_in=0):
        self.answers = list(answers)
        self.tokens_out = tokens_out
        self.tokens_in = tokens_in
        self.calls = []

    def __call__(self, messages, schema, temperature, seed, max_tokens):
        self.calls.append({"messages": messages, "schema": schema, "temperature": temperature,
                           "max_tokens": max_tokens})
        # The last answer is repeated for ever.
        data = self.answers.pop(0) if len(self.answers) > 1 else self.answers[0]
        if callable(data):
            data = data(len(self.calls))
        used = min(self.tokens_out, max_tokens)
        tokens_in = self.tokens_in(len(self.calls)) if callable(self.tokens_in) else self.tokens_in
        return Reply(data, json.dumps(data), tokens_in, 0, used, 1, 1)


def fake_tests(passes_when):
    """Tests without Docker: the bug counts as fixed when the text is in the code."""

    def run_tests(folder, test_file, timeout=10):
        source = (folder / "courier" / "dispatch.py").read_text(encoding="utf-8")
        names = ("test_van_can_be_filled_to_the_limit", "test_too_heavy_parcel_stays")
        if passes_when in source:
            return TestResult(names, (), 0, "2 passed")
        return TestResult(names[1:], names[:1], 1, "courier/dispatch.py:22: in has_room\nE assert")

    return run_tests


@pytest.fixture
def play(task, tmp_path):
    """Run the agent with fake answers. Return (result, model, events)."""
    from bugfix import agent

    def start(answers, setup="A1", passes_when="<= self.max_kg", **options):
        config = options.pop("config", agent.SETUPS[setup])
        model = FakeModel(answers, **options)
        trace = Trace(tmp_path / "trace.jsonl", "run")
        result = agent.run(task, config, trace, chat=model, run_tests=fake_tests(passes_when))
        trace.close()
        return result, model, read_trace(tmp_path / "trace.jsonl")

    return start
