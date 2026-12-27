"""Search the code by words (BM25) and by meaning (embeddings)."""

import ast
import hashlib
import math
import re
from collections import Counter
from dataclasses import dataclass

import numpy as np

from bugfix import llm
from bugfix.trace import ROOT
from bugfix.workspace import functions_of

VECTORS = ROOT / "var" / "vectors"
HIT_LINES = 12
# The embedding model was trained to get this sentence before a question.
QUERY_PREFIX = "Instruct: Given a bug report or question, find the code that is about it\nQuery: "


@dataclass(frozen=True)
class Chunk:
    path: str
    name: str
    start: int
    text: str


def chunks_by_function(path, text):
    """One chunk for each function or method, and one for the rest of the file."""
    lines = text.splitlines()
    chunks, used = [], set()
    for label, node in functions_of(ast.parse(text)):
        first = min([node.lineno] + [d.lineno for d in node.decorator_list])
        chunks.append(Chunk(path, label, first, "\n".join(lines[first - 1:node.end_lineno])))
        used.update(range(first, node.end_lineno + 1))
    rest = [line for number, line in enumerate(lines, 1) if number not in used and line.strip()]
    if rest:
        chunks.append(Chunk(path, "(top of file)", 1, "\n".join(rest)))
    return chunks


def words(text):
    """Split code into words: takeBack, take_back and "take back" become the same."""
    text = re.sub(r"([a-z])([A-Z])", r"\1 \2", text)
    return [w for w in re.findall(r"[a-z0-9]+", text.lower()) if len(w) > 1]


def bm25_scores(query, documents, k1=1.5, b=0.75):
    """Rare words count more. Repeats count less each time. Long texts are corrected."""
    counts = [Counter(words(d)) for d in documents]
    lengths = [sum(c.values()) for c in counts]
    average = sum(lengths) / len(lengths) or 1
    scores = np.zeros(len(documents))
    for word in set(words(query)):
        containing = sum(1 for c in counts if word in c)
        if not containing:
            continue
        rarity = math.log(1 + (len(documents) - containing + 0.5) / (containing + 0.5))
        for i, c in enumerate(counts):
            bottom = c[word] + k1 * (1 - b + b * lengths[i] / average)
            scores[i] += rarity * c[word] * (k1 + 1) / bottom
    return scores


def fuse(rankings, k=60):
    """Reciprocal rank fusion: only the place in each list counts, not the score."""
    points = Counter()
    for ranking in rankings:
        for place, item in enumerate(ranking, start=1):
            points[item] += 1 / (k + place)
    return [item for item, _ in points.most_common()]


def embed_saved(texts):
    """Embed texts, but reuse vectors that are already on disk."""
    VECTORS.mkdir(parents=True, exist_ok=True)
    paths = [VECTORS / (hashlib.sha256(t.encode()).hexdigest()[:24] + ".npy") for t in texts]
    missing = [i for i, path in enumerate(paths) if not path.exists()]
    for at in range(0, len(missing), 16):
        batch = missing[at:at + 16]
        for i, row in zip(batch, llm.embed([texts[i] for i in batch])):
            np.save(paths[i], row)
    return np.array([np.load(path) for path in paths])


class Index:
    def __init__(self, files, chunker=chunks_by_function):
        self.chunks = [c for path, text in files.items() for c in chunker(path, text)]
        self.texts = [f"{c.path} {c.name}\n{c.text}" for c in self.chunks]

    def search(self, query, k=5, mode="hybrid"):
        """Return the k best chunks. Mode is words, vectors or hybrid."""
        rankings = []
        if mode in ("words", "hybrid"):
            scores = bm25_scores(query, self.texts)
            order = np.argsort(-scores, kind="stable")
            rankings.append([int(i) for i in order if scores[i] > 0])
        if mode in ("vectors", "hybrid"):
            # A few dozen chunks: comparing with all of them is exact and fast.
            vectors = embed_saved(self.texts)
            likeness = vectors @ llm.embed([QUERY_PREFIX + query])[0]
            rankings.append([int(i) for i in np.argsort(-likeness, kind="stable")])
        return [self.chunks[i] for i in fuse(rankings)[:k]]
