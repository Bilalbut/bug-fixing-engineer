"""Search, and AC10: the live check of the cache."""

import numpy as np
import pytest

from bugfix import bugset, llm, search


def files():
    return bugset.package_files("shop")


def test_chunks_follow_functions():
    chunks = search.chunks_by_function("shop/stock.py", files()["shop/stock.py"])
    names = [c.name for c in chunks]
    assert "Stock.release" in names and "(top of file)" in names
    release = chunks[names.index("Stock.release")]
    assert release.text.startswith("    def release") and "max(0" in release.text


def test_word_search_finds_the_function():
    hits = search.Index(files()).search("release reserved stock", mode="words")
    assert hits[0].name == "Stock.release"


def test_words_split_names():
    assert search.words("takeBack take_back x") == ["take", "back", "take", "back"]


def test_fusion_likes_items_that_are_high_in_both_lists():
    assert search.fuse([["a", "b", "c"], ["b", "d", "a"]])[0] == "b"


def test_hybrid_search_uses_both(monkeypatch):
    index = search.Index(files())
    target = next(i for i, c in enumerate(index.chunks) if c.name == "format_cents")
    vectors = np.eye(len(index.texts))
    monkeypatch.setattr(search, "embed_saved", lambda texts: vectors)
    release = next(i for i, c in enumerate(index.chunks) if c.name == "Stock.release")
    monkeypatch.setattr(llm, "embed", lambda texts: vectors[[target]] + vectors[[release]] / 2)
    assert target == index.chunks.index(index.search("zzz", mode="vectors")[0])
    names = [c.name for c in index.search("release reserved stock", mode="hybrid")]
    assert "Stock.release" == names[0]


@pytest.mark.live
def test_ac10_a_new_turn_uses_the_cache():
    code = "\n\n".join(files().values())[:9000]
    schema = {"type": "object", "properties": {"a": {"type": "string"}}, "required": ["a"]}
    messages = [{"role": "system", "content": "Answer in a few words."}, {"role": "user", "content": code}]
    first = llm.chat(messages, schema, 0, 1, 40)
    messages += [{"role": "assistant", "content": first.text}, {"role": "user", "content": "And now?"}]
    second = llm.chat(messages, schema, 0, 1, 40)
    print(f"cached {second.cached} of {second.tokens_in} tokens")
    assert second.cached > 0.8 * second.tokens_in
