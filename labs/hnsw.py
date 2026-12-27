"""HNSW written by hand: find near vectors without comparing with all of them.

Think of a road map. The top layer has a few motorways, the bottom layer has
all streets. A search starts at the top, drives close to the goal, and goes
down one layer at a time.

The agent does NOT use this. It searches a few dozen functions, and for so few
an exact search is simpler and has no misses.

py -m labs.hnsw embed    turn functions from Python's standard library into vectors
py -m labs.hnsw run      build graphs and measure them
"""

import ast
import heapq
import json
import math
import random
import sys
import sysconfig
from pathlib import Path

import numpy as np

from bugfix.trace import ROOT
from bugfix.workspace import functions_of

VECTORS = ROOT / "var" / "labs" / "stdlib.npz"
RESULTS = ROOT / "results" / "labs"
ITEMS, QUERIES = 2000, 100
LINKS = (4, 8, 16)  # called M in the paper
EF_SEARCH = (10, 20, 50, 100, 200)
EF_BUILD = 100
NEAREST = 10


class HNSW:
    def __init__(self, dimensions, links, ef_build=EF_BUILD, seed=1):
        self.links, self.ef_build = links, ef_build
        self.vectors = np.zeros((0, dimensions), dtype=np.float32)
        self.layers = []  # each layer is {item: [neighbours]}
        self.start = None
        self.random = random.Random(seed)
        self.distances = 0  # how many comparisons were made

    def distance(self, query, items):
        """Vectors have length 1, so 1 - dot product is the cosine distance."""
        self.distances += len(items)
        return 1 - self.vectors[items] @ query

    def add_all(self, vectors):
        self.vectors = vectors
        for item in range(len(vectors)):
            self.add(item)

    def add(self, item):
        """Choose a random top layer, then link to near items from there down."""
        top = int(-math.log(1 - self.random.random()) / math.log(self.links))
        query = self.vectors[item]
        near = [self.start] if self.start is not None else []
        for number in range(len(self.layers) - 1, -1, -1):
            layer = self.layers[number]
            if number > top:
                near = [self.search_layer(query, near, 1, layer)[0][1]]
                continue
            found = self.search_layer(query, near, self.ef_build, layer)
            near = [other for _, other in found]
            layer[item] = near[:self.links]
            for other in layer[item]:
                self.link_back(layer, other, item, number)
        while len(self.layers) <= top:
            self.layers.append({item: []})
            self.start = item

    def link_back(self, layer, item, new, number):
        """Links go both ways. With too many, only the nearest ones stay."""
        limit = self.links * 2 if number == 0 else self.links
        layer[item].append(new)
        if len(layer[item]) > limit:
            order = np.argsort(self.distance(self.vectors[item], layer[item]))
            layer[item] = [layer[item][i] for i in order[:limit]]

    def search_layer(self, query, starts, ef, layer, path=None):
        """Walk to better neighbours. Keep the `ef` best items seen so far."""
        seen = set(starts)
        first = list(zip(self.distance(query, starts).tolist(), starts))
        to_visit = list(first)
        heapq.heapify(to_visit)
        best = [(-d, item) for d, item in first]  # the worst of the best is on top
        heapq.heapify(best)
        while to_visit:
            d, item = heapq.heappop(to_visit)
            if d > -best[0][0] and len(best) >= ef:
                break  # everything left is further away than what we have
            if path is not None:
                path.append(item)
            fresh = [other for other in layer[item] if other not in seen]
            if not fresh:
                continue
            seen.update(fresh)
            for d, other in zip(self.distance(query, fresh).tolist(), fresh):
                if len(best) < ef or d < -best[0][0]:
                    heapq.heappush(to_visit, (d, other))
                    heapq.heappush(best, (-d, other))
                    if len(best) > ef:
                        heapq.heappop(best)
        return sorted((-d, item) for d, item in best)

    def search(self, query, k, ef, paths=None):
        """Return the k nearest items. `paths` collects the way, for the drawing."""
        near = [self.start]
        for number in range(len(self.layers) - 1, -1, -1):
            path = [] if paths is not None else None
            width = max(ef, k) if number == 0 else 1
            found = self.search_layer(query, near, width, self.layers[number], path)
            near = [item for _, item in found]
            if paths is not None:
                paths.append({"layer": number, "visited": path})
        return near[:k]


def exact(vectors, query, k):
    return np.argsort(-(vectors @ query), kind="stable")[:k].tolist()


def measure(vectors, queries, links, efs=EF_SEARCH, k=NEAREST):
    """Build one graph. Return recall and work for each ef_search."""
    graph = HNSW(vectors.shape[1], links)
    graph.add_all(vectors)
    truth = [set(exact(vectors, q, k)) for q in queries]
    rows = []
    for ef in efs:
        graph.distances = 0
        hits = sum(len(true & set(graph.search(q, k, ef))) for q, true in zip(queries, truth))
        rows.append({"ef_search": ef, "recall": round(hits / (k * len(queries)), 4),
                     "distances": round(graph.distances / len(queries), 1)})
    link_count = sum(len(n) for layer in graph.layers for n in layer.values())
    return {"links": links, "layers": [len(layer) for layer in graph.layers],
            "stored_links": link_count, "searches": rows}


def small_example(count=60, seed=35):
    """A real small graph on a circle, for the drawing on the page."""
    angles = np.random.default_rng(seed).uniform(0, 2 * np.pi, count)
    vectors = np.stack([np.cos(angles), np.sin(angles)], axis=1).astype(np.float32)
    graph = HNSW(2, 4, ef_build=20, seed=seed)
    graph.add_all(vectors)
    query = np.array([math.cos(2.2), math.sin(2.2)], dtype=np.float32)
    paths = []
    found = graph.search(query, 3, 5, paths)
    layers = [{str(item): list(map(int, near)) for item, near in layer.items()} for layer in graph.layers]
    return {"angles": [round(float(a), 4) for a in angles], "query_angle": 2.2, "layers": layers,
            "paths": paths, "found": found, "exact": exact(vectors, query, 3)}


# --- data ------------------------------------------------------------------

def library_functions():
    """Read functions from Python's own standard library."""
    folder = Path(sysconfig.get_paths()["stdlib"])
    skip = {"test", "tests", "idlelib", "lib2to3", "site-packages", "__pycache__", "idle_test"}
    found = {}
    for path in sorted(folder.rglob("*.py")):
        name = path.relative_to(folder)
        if skip & set(name.parts):
            continue
        try:
            text = path.read_text(encoding="utf-8")
            tree = ast.parse(text)
        except (SyntaxError, ValueError):
            continue
        lines = text.splitlines()
        for label, node in functions_of(tree):
            if node.end_lineno - node.lineno >= 4:
                body = "\n".join(lines[node.lineno - 1:node.end_lineno])
                found[body[:1500]] = f"{name.as_posix()}:{label}"
    return [(label, body) for body, label in found.items()]


def embed():
    from bugfix import llm
    functions = library_functions()
    chosen = random.Random(1).sample(functions, ITEMS + QUERIES)
    rows = []
    for at in range(0, len(chosen), 20):
        rows.append(llm.embed([body for _, body in chosen[at:at + 20]]))
        print(f"{min(at + 20, len(chosen))}/{len(chosen)}", flush=True)
    VECTORS.parent.mkdir(parents=True, exist_ok=True)
    np.savez(VECTORS, vectors=np.concatenate(rows), pool=len(functions))
    return 0


def run():
    data = np.load(VECTORS)
    items, queries = data["vectors"][:ITEMS], data["vectors"][ITEMS:]
    graphs = []
    for links in LINKS:
        graphs.append(measure(items, queries, links))
        print(graphs[-1], flush=True)
    result = {
        "items": len(items), "queries": len(queries), "dimensions": items.shape[1],
        "pool": int(data["pool"]), "nearest": NEAREST, "ef_build": EF_BUILD,
        "exact_distances": len(items), "graphs": graphs, "example": small_example(),
    }
    save("hnsw", result)
    return 0


def save(name, result):
    RESULTS.mkdir(parents=True, exist_ok=True)
    text = json.dumps(result, indent=1) + "\n"
    (RESULTS / f"{name}.json").write_text(text, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    commands = {"embed": embed, "run": run}
    if len(sys.argv) != 2 or sys.argv[1] not in commands:
        sys.exit(__doc__)
    sys.exit(commands[sys.argv[1]]())
