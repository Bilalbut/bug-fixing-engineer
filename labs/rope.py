"""RoPE: how the model knows the order of words. YaRN: how to stretch it.

RoPE turns pairs of numbers by an angle that grows with the position. When two
words are compared, only the difference of their angles is left. So the model
sees "five words apart", not "word 1000 and word 1005".

The model in this project uses RoPE. YaRN is only shown here: it is for texts
longer than the model was trained for, and our window is far below that.

py -m labs.rope
"""

import math
import sys

import numpy as np

from labs.hnsw import save

# These settings belong to qwen3.5:9b. labs/model_labs.py reads them from Ollama.
DIMENSIONS = 64
BASE = 10_000_000
TRAINED_LENGTH = 262_144


def turn_speeds(dimensions=DIMENSIONS, base=BASE):
    """Angle per position for each pair. The first pair is fast, the last is slow."""
    return base ** (-np.arange(0, dimensions, 2) / dimensions)


def rotate(vector, position, speeds):
    """Turn every pair (x, y) by position * speed."""
    x, y = vector[0::2], vector[1::2]
    angle = position * speeds
    turned = np.empty_like(vector)
    turned[0::2] = x * np.cos(angle) - y * np.sin(angle)
    turned[1::2] = x * np.sin(angle) + y * np.cos(angle)
    return turned


def match(query, key, query_at, key_at, speeds):
    """How well two words match when they stand at these positions."""
    return float(rotate(query, query_at, speeds) @ rotate(key, key_at, speeds))


def linear_speeds(speeds, factor):
    """The simple way to stretch: every pair turns slower. Near words blur."""
    return speeds / factor


def yarn_speeds(speeds, factor, trained=TRAINED_LENGTH, base=BASE, fast=32, slow=1):
    """YaRN: keep the fast pairs, slow down the slow ones, and blend in between.

    A pair that makes more than `fast` full turns inside the trained length is
    left alone. One that makes less than `slow` turns is stretched fully.
    """
    size = len(speeds) * 2

    def pair_with(turns):
        return size * math.log(trained / (turns * 2 * math.pi)) / (2 * math.log(base))

    low, high = max(0, math.floor(pair_with(fast))), min(size - 1, math.ceil(pair_with(slow)))
    blend = np.clip((np.arange(len(speeds)) - low) / max(high - low, 1), 0, 1)
    return speeds * (1 - blend) + speeds / factor * blend


def main():
    speeds = turn_speeds()
    words = np.random.default_rng(3).normal(size=(2, DIMENSIONS))
    shifts = [{"query_at": a, "key_at": a + gap, "gap": gap,
               "match": round(match(words[0], words[1], a, a + gap, speeds), 6)}
              for gap in (5, 50) for a in (0, 100, 4000, 200_000)]
    factor = 4
    yarn = yarn_speeds(speeds, factor)
    save("rope", {
        "dimensions": DIMENSIONS, "base": BASE, "trained_length": TRAINED_LENGTH,
        "speeds": speeds.tolist(), "shifts": shifts,
        "yarn": {"factor": factor, "speeds": yarn.tolist(),
                 "linear": linear_speeds(speeds, factor).tolist(),
                 "kept": (yarn / speeds).round(4).tolist()},
    })
    for row in shifts:
        print(row)
    return 0


if __name__ == "__main__":
    sys.exit(main())
