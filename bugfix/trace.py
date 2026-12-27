"""A diary of one run: one JSON object per line."""

import json
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class Trace:
    def __init__(self, path, run_id):
        self.run_id = run_id
        self.step = 0
        self._started = time.perf_counter()
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        # A model can send half of an emoji. It is saved as \\udXXX, which is still good JSON.
        self._file = open(path, "w", encoding="utf-8", newline="\n", errors="backslashreplace")

    def write(self, stage, type_, /, **data):
        self.step += 1
        event = {
            "run_id": self.run_id,
            "step": self.step,
            "stage": stage,
            "type": type_,
            "t_ms": round((time.perf_counter() - self._started) * 1000),
            "data": data,
        }
        line = json.dumps(event, ensure_ascii=False)
        # The folder holds the user's name, and traces are published.
        line = line.replace(json.dumps(str(ROOT))[1:-1], "<project>")
        self._file.write(line + "\n")
        self._file.flush()

    def close(self):
        self._file.close()


def read_trace(path):
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines]
