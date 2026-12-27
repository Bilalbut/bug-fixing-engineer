"""The labs, on small made-up data. AC16 also checks the saved result."""

import json

import numpy as np
import pytest

from bugfix import bugset
from bugfix.score import RESULTS
from labs import hnsw, model_labs, rope


def random_vectors(count, dimensions=24, seed=0):
    rows = np.random.default_rng(seed).normal(size=(count, dimensions)).astype(np.float32)
    return rows / np.linalg.norm(rows, axis=1, keepdims=True)


def test_ac16_hnsw_finds_most_with_less_work():
    rows = random_vectors(620)
    result = hnsw.measure(rows[:600], rows[600:], links=8, efs=(10, 80))
    small, large = result["searches"]
    assert large["recall"] >= small["recall"]
    assert large["recall"] >= 0.9
    assert small["distances"] < large["distances"] < 600
    assert result["layers"][0] == 600 and len(result["layers"]) > 1


def test_ac16_layers_get_smaller_and_links_stay_limited():
    graph = hnsw.HNSW(24, 4)
    graph.add_all(random_vectors(300))
    sizes = [len(layer) for layer in graph.layers]
    assert sizes == sorted(sizes, reverse=True)
    assert max(len(n) for n in graph.layers[0].values()) <= 8
    assert graph.search(graph.vectors[17], 1, 20) == [17]


def test_ac16_saved_result():
    path = RESULTS / "labs" / "hnsw.json"
    if not path.exists():
        pytest.skip("not measured yet")
    data = json.loads(path.read_text(encoding="utf-8"))
    best = [g["searches"][-1] for g in data["graphs"]]
    assert max(s["recall"] for s in best) >= 0.9
    assert all(s["distances"] < data["exact_distances"] for s in best)


def test_rope_only_sees_the_distance():
    speeds = rope.turn_speeds()
    a, b = np.random.default_rng(1).normal(size=(2, 64))
    near = rope.match(a, b, 3, 10, speeds)
    far = rope.match(a, b, 90_003, 90_010, speeds)
    assert near == pytest.approx(far, abs=1e-6)
    assert near != pytest.approx(rope.match(a, b, 3, 11, speeds), abs=1e-3)


def test_yarn_keeps_fast_pairs_and_stretches_slow_ones():
    speeds = rope.turn_speeds()
    kept = rope.yarn_speeds(speeds, 4) / speeds
    assert kept[0] == pytest.approx(1) and kept[-1] == pytest.approx(0.25)
    assert all(kept[:-1] >= kept[1:] - 1e-12)


def test_retrieval_knows_the_broken_place():
    for bug_id in bugset.bug_ids():
        bug = bugset.read_bug(bug_id)
        places = model_labs.broken_places(bug)
        text = bugset.broken_files(bug)[places[0][0]]
        chunks = model_labs.search.chunks_by_function(places[0][0], text)
        lines = model_labs.chunks_by_lines(places[0][0], text)
        assert model_labs.is_hit(lines, places), bug_id
        assert model_labs.is_hit(chunks, places), bug_id
        assert len(places) == (2 if bug_id == "planner-old-day-view" else len(places)) > 0


def test_first_lines_shows_the_same_amount():
    chunks = [model_labs.search.Chunk("a.py", str(i), 1, "x\n" * 7) for i in range(9)]
    taken = model_labs.first_lines(chunks, 16)
    assert [len(c.text.splitlines()) for c in taken] == [7, 7, 2]


def test_context_lab_reads_traces(tmp_path, monkeypatch):
    events = [
        {"type": "llm", "data": {"tokens_in": 6100, "cached": 5900}},
        {"type": "compact", "data": {}},
        {"type": "llm", "data": {"tokens_in": 4000, "cached": 3600}},
    ]
    (tmp_path / "x-A1.jsonl").write_text("\n".join(json.dumps(e) for e in events))
    saved = {}
    monkeypatch.setattr(model_labs, "save", saved.__setitem__)
    model_labs.context(tmp_path)
    assert saved["context"]["compactions"] == [
        {"run": "x-A1", "before": 6100, "after": 4000, "cached_after": 3600}]
    assert saved["context"]["largest"][0]["largest"] == 6100
