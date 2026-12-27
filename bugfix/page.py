"""Build web/index.html from the template and the result files.

py -m bugfix.page

All numbers come from files in results/. The template names the file and the
value, like {{summary.json:setups.A1.fixed}}. Nothing is typed in by hand.
"""

import json
import re
import sys
from pathlib import Path

from bugfix import story
from bugfix.score import RESULTS, read_runs
from bugfix.trace import ROOT, read_trace

TEMPLATE = ROOT / "web" / "template.html"
PAGE = ROOT / "web" / "index.html"
LABS = ("facts", "cache", "sampling", "retrieval", "context", "hnsw", "rope", "server_memory")
MISSING = "not measured"
PLACE = re.compile(r"\{\{([\w/-]+\.json):([\w.-]+)(?:\|(\w+))?\}\}")


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def read_traces(folder):
    return {path.stem: read_trace(path) for path in sorted(folder.glob("*.jsonl"))}


def collect(results=RESULTS):
    """Put all result files into one object for the page."""
    rounds = sorted(path for path in (results / "tuning").glob("*") if path.is_dir())
    notes = read_json(results / "tuning" / "notes.json") or {}
    traces = read_traces(results / "traces")
    if rounds:  # the last practice round used the same code as the scored runs
        traces.update(read_traces(rounds[-1] / "traces"))
    return {
        "summary": read_json(results / "summary.json"),
        "story": read_json(results / "story.json"),
        "bugset": read_json(results / "bugset.json"),
        "runs": read_runs(results / "runs.jsonl"),
        "tuning": [{"name": r.name, "note": notes.get(r.name, ""), "runs": read_runs(r / "runs.jsonl")} for r in rounds],
        "labs": {name: read_json(results / "labs" / f"{name}.json") for name in LABS},
        "traces": traces,
    }


def look_up(results, file, keys):
    value = read_json(results / file)
    for key in keys.split("."):
        if isinstance(value, list) and re.fullmatch(r"-?\d+", key) and int(key) < len(value):
            value = value[int(key)]
        elif isinstance(value, dict) and key in value:
            value = value[key]
        else:
            return None
    return value


def show(value, style):
    if value is None:
        return MISSING
    if style == "pct":
        return f"{value * 100:.1f}%"
    if style == "whole":
        return f"{value * 100:.0f}%"
    if isinstance(value, int) and not isinstance(value, bool):
        return f"{value:,}"
    return str(value)


def build(results=RESULTS, template=TEMPLATE):
    text = template.read_text(encoding="utf-8")
    text = PLACE.sub(lambda m: show(look_up(results, m[1], m[2]), m[3]), text)
    # "<" is written in another way, so text from a trace can never start a tag.
    data = json.dumps(collect(results), ensure_ascii=False).replace("<", "\\u003c")
    return text.replace("__DATA__", data, 1)


def main():
    story.write()
    PAGE.write_text(build(), encoding="utf-8", newline="\n")
    print(f"wrote {PAGE.relative_to(ROOT).as_posix()}, {PAGE.stat().st_size // 1024} KB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
