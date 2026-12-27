"""AC17 and AC19: every number on the page comes from a result file."""

import json
import re
import shutil

import pytest

from bugfix import page
from bugfix.score import RESULTS
from bugfix.trace import ROOT

# Names that contain a digit but are not measured.
NAMES = {"BM25"}


def embedded(html):
    return json.loads(re.search(r'<script id="data"[^>]*>(.*?)</script>', html, re.S)[1])


def visible_text(html):
    html = re.sub(r"<(script|style)\b.*?</\1>", "", html, flags=re.S)
    return re.sub(r"<[^>]+>", " ", html)


def test_ac17_the_data_equals_the_files():
    html = page.build()
    assert embedded(html) == json.loads(json.dumps(page.collect()))
    assert "{{" not in html.split('<script id="data"')[0]


def test_ac17_no_typed_numbers_in_the_template():
    text = page.PLACE.sub("", visible_text(page.TEMPLATE.read_text(encoding="utf-8")))
    found = [word for word in re.findall(r"\S*\d\S*", text) if word.strip(".,:") not in NAMES]
    assert found == []


def test_ac17_no_typed_results_in_the_script():
    script = page.TEMPLATE.read_text(encoding="utf-8").split("</main>")[1]
    for text in re.findall(r'"[^"\n]*"', script):
        assert not re.search(r"\d+(\.\d+)?\s?(%|ms|tokens|of \d)", text) or "width" in text, text


def test_ac17_a_changed_value_changes_the_page(tmp_path):
    results = tmp_path / "results"
    shutil.copytree(RESULTS, results)
    (results / "labs").mkdir(exist_ok=True)
    cache = {"calls": [{"name": n, "tokens_in": 10, "cached": 0, "read_ms": 98765} for n in "abcd"]}
    (results / "labs" / "cache.json").write_text(json.dumps(cache))
    html = page.build(results)
    assert "98,765 ms" in visible_text(html)
    assert embedded(html)["labs"]["cache"] == cache


def test_missing_numbers_say_so(tmp_path):
    html = page.build(tmp_path)
    assert "not measured" in visible_text(html)
    assert embedded(html)["summary"] is None


def test_text_from_a_trace_cannot_become_html(tmp_path):
    folder = tmp_path / "traces"
    folder.mkdir()
    bad = "</script><img src=x onerror=alert(1)>"
    (folder / "x-A1.jsonl").write_text(json.dumps({"type": "seed", "data": {"text": bad}}))
    html = page.build(tmp_path)
    assert bad not in html
    assert embedded(html)["traces"]["x-A1"][0]["data"]["text"] == bad


def test_the_page_uses_no_network_and_no_inner_html():
    text = page.TEMPLATE.read_text(encoding="utf-8")
    assert "innerHTML" not in text and "fetch(" not in text and "@import" not in text
    links = set(re.findall(r"https?://[^\s\"'<>)]+", text))
    assert links <= {"http://www.w3.org/2000/svg"}


@pytest.mark.parametrize("path", ["README.md", "web/template.html"])
def test_ac19_limits_are_named(path):
    text = (ROOT / path).read_text(encoding="utf-8")
    assert "HNSW" in text and "YaRN" in text and "small sample" in text
    assert "not used by the agent" in text.lower()
