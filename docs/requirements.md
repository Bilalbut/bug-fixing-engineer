# Requirements

## The goal

An autonomous engineer that runs on one PC. It gets a broken Python project,
finds the cause, changes the code, runs the tests in a sandbox and learns from
each failure until the bug is fixed or it runs out of tries. Nobody helps it
during a run.

The main question: how reliable can a small local model become when the system
around it is good? A scoreboard shows what each part adds.

## It should also teach

The project covers a wide range of AI ideas, and uses them for real where it
can: context window, KV cache, RoPE scaling, HNSW, embeddings, hybrid search,
tool calling, planning, reflection, memory, evals and more. Every part must be
simple enough to explain in an interview.

## Rules

- Everything runs locally: Ollama with `qwen3.5:9b`, 8 GB graphics card.
- Code written by the model runs only in a container without internet access.
- The agent never sees the hidden tests, and cannot change the tests it sees.
- Results are measured, never invented. Small samples are called small.
- Bugs and projects are made up.
