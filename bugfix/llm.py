"""The only file that talks to the model. Ollama runs on this PC."""

import json
import time
import urllib.error
import urllib.request
from dataclasses import dataclass

import numpy as np

# "localhost" took 2 seconds per call here, 127.0.0.1 takes 1 millisecond.
URL = "http://127.0.0.1:11434"
MODEL = "qwen3.5:9b"
EMBED_MODEL = "qwen3-embedding:0.6b"
CONTEXT_TOKENS = 8192


class OllamaFault(Exception):
    """Ollama did not answer. This is never counted as a failed bug fix."""


@dataclass(frozen=True)
class Reply:
    data: dict | None  # None when the text is not complete JSON
    text: str
    tokens_in: int
    cached: int
    tokens_out: int
    ms: int
    read_ms: int  # time spent reading the new part of the prompt


# An empty proxy list makes sure that requests stay on this PC.
_opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def post(path, body, timeout=120):
    request = urllib.request.Request(
        URL + path,
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    try:
        with _opener.open(request, timeout=timeout) as response:
            return json.load(response)
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as error:
        raise OllamaFault(f"{path}: {error}") from error


def chat(messages, schema, temperature, seed, max_tokens):
    """Ask for one answer that must fit the JSON schema."""
    body = {
        "model": MODEL,
        "messages": messages,
        "stream": False,
        "think": False,
        "format": schema,
        "keep_alive": "10m",
        "options": {
            "num_ctx": CONTEXT_TOKENS,
            "num_predict": max_tokens,
            "temperature": temperature,
            "top_p": 0.95,
            # The model's default of 1.5 punishes repeated words. Code repeats words.
            "presence_penalty": 0,
            "seed": seed,
        },
    }
    started = time.perf_counter()
    answer = post("/api/chat", body)
    ms = round((time.perf_counter() - started) * 1000)
    text = answer["message"]["content"]
    return Reply(
        data=read_json(text),
        text=text,
        tokens_in=answer.get("prompt_eval_count", 0),
        cached=answer.get("prompt_eval_cached_count", 0),
        tokens_out=answer.get("eval_count", 0),
        ms=ms,
        read_ms=round(answer.get("prompt_eval_duration", 0) / 1e6),
    )


def read_json(text):
    """An answer that hits the token limit is cut off, so it may not parse."""
    try:
        data = json.loads(text)
    except ValueError:
        return None
    return data if isinstance(data, dict) else None


def embed(texts, on_cpu=True):
    """Turn texts into rows of numbers with length 1."""
    # On the CPU, so the big model can stay on the graphics card.
    options = {"num_ctx": 1024}
    if on_cpu:
        options["num_gpu"] = 0
    body = {"model": EMBED_MODEL, "input": texts, "options": options, "keep_alive": "10m"}
    rows = np.array(post("/api/embed", body)["embeddings"], dtype=np.float32)
    return rows / np.linalg.norm(rows, axis=1, keepdims=True)
