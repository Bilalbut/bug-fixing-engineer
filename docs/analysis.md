# Analysis: which AI ideas belong in this project, and why

**In one line:** a hand-written agent loop around qwen3.5:9b, a locked Docker sandbox, code search, and a scoreboard that shows what each part adds.

I ran small read-only probes on this machine on 27 Dec 2026. "Measured" means one or a few calls, not a benchmark.

## Findings that change the design

1. **qwen3.5 is a hybrid.** Of 32 layers, 8 are normal attention and 24 are Gated DeltaNet, a layer that keeps a fixed-size running summary [local `/api/show`, S1]. Only the 8 attention layers have a growing KV cache.
   - Maths: 8 layers × 8,192 tokens × 4 heads × 256 × 2 (K and V) × 2 bytes = 256 MiB. Ollama's log says exactly 256.00 MiB.
   - Full attention in all 32 layers would need 1 GiB.
2. **A running summary cannot be rewound to any point.** The server saves checkpoints of about 50 MiB each, up to 32 (log). It reuses the prompt only up to a checkpoint, so the agent's history should be **append-only**.
3. **Cache hits are directly visible** (measured, about 3,900-token prompt):

| Call | prompt_eval_count | cached_count | prompt time |
|---|---|---|---|
| Cold | 3,924 | 0 | 1,971 ms |
| Same prompt again | 3,924 | 3,920 | 61 ms |
| New turn added | 3,952 | 3,920 | 148 ms |
| First code line changed | 3,924 | 0 | 1,800 ms |

   `prompt_eval_count` is the whole prompt. `prompt_eval_duration` covers only the uncached part [S2].

4. **Use `127.0.0.1`, not `localhost`.** Version checks took about 2.03 s against under 1 ms. The likely cause is IPv6 being tried first (my inference).
5. **The model's defaults are wrong for code:** temperature 1 and presence_penalty 1.5. Qwen recommends 0.6 and 0.0 for precise coding in thinking mode [S1]. Set both on every call.

## 1. Concept map

**Used for real in the agent**

| Concept | Simple meaning | Where | What the user sees |
|---|---|---|---|
| Context window, token budget | How much text the model can see at once | Context builder: 8k window, fixed share per part | Token bar per step |
| KV cache, prefix reuse | Saved work for text already read | Fixed system prompt first, history only added at the end | Cached tokens and ms per step |
| Flash attention | Same attention answer, less memory | Ollama; already auto-enabled (log) | Log line |
| Quantisation | Weights stored in fewer bits | 9b runs as Q4_K_M | 6.4 GB loaded, 13% on CPU |
| Embeddings | Text turned into numbers by meaning | qwen3-embedding:0.6b, 1,024 numbers | 128 functions in 10 s |
| BM25 + rank fusion | Word match and meaning match, merged by rank | `search_code` | Hit@5 for each and combined |
| AST chunking | Cut code at function borders, not every N lines | Indexer | Hit@5 against fixed-line chunks |
| Sampling, temperature | How random the next word is | Low for diagnosis, higher for extra candidates | Number of different patches |
| Constrained decoding | Invalid JSON tokens are blocked | Diagnosis and reflection notes | Parse failures |
| Tool calling | Model asks our code to act | read, search, edit, run tests | Invalid-call rate |
| ReAct loop | Think, act, look, repeat | Core loop | Timeline |
| Planning, reflection | Write a guess; after failure write what was wrong | Hypothesis record | Ablation row |
| Compaction | Shorten old history | At about 75% full, once | Tokens saved, and the cache miss it causes |
| Best-of-N | Try several patches, let tests choose | Repair step | Ablation row |
| Rollback | Undo a bad attempt | Git reset in the workspace | Undo events |
| Sandboxing | Run code in a locked box | Docker | Network and escape checks |
| Prompt injection | Text in files pretending to be orders | Two trap bugs with hostile comments | Whether it obeyed |
| Evals, ablation | Switch parts on and off, count | Scoreboard | Bars with error ranges |
| Tracing | A diary of every step | JSONL file and HTML viewer | Whole run replay |
| Memory across runs | Lessons kept from old bugs | SQLite; **off during scoring** | Separate small demo |

**Only honest as small labs**

- **HNSW** (a layered graph for fast nearest search). A small repo has a few hundred chunks, so exact search is correct there. Lab: about 3,000 of the 15,713 functions in Python's standard library (about 4 minutes to embed, extrapolated). Settings [S3]:
  - M = links per item; costs memory.
  - ef_construction = care taken while building.
  - ef_search = care taken while searching.
  - Plot recall@10 against speed, with exact search as the truth.
- **RoPE** (position stored as rotation). The model uses it for real: base 10,000,000, on 64 dimensions, and only in the 8 attention layers. Lab: draw the rotations in NumPy and show that only relative distance matters.
- **RoPE scaling / YaRN** (stretching positions past the trained length). **Not useful here.**
  - Native context is 262,144 tokens. Qwen advises YaRN only beyond that and warns it may hurt shorter text [S1].
  - Ollama documents no rope setting [S4]. When I sent two, the log said "invalid option provided".
  - At full native length the KV cache alone would be about 8 GiB (calculated).
  - Lab: NumPy curves only. Do not claim the agent uses it.
- **KV cache quantisation.** `OLLAMA_KV_CACHE_TYPE` = f16, q8_0 or q4_0. It is global and needs flash attention [S5]. At 8k, q8_0 should save only about 120 MiB (calculated), because the cache is already small. It needs an Ollama restart, so document it as an optional manual lab.

## 2. Stack

- **Own loop, no LangGraph.** LangGraph offers persistence, resume and human pauses, and does not dictate prompts or architecture [S6]. One short unattended run needs none of that, and the user must explain every line. The README should say when LangGraph would be right.
- **Python 3.13 on Windows** (`py` works; `python` does not in Git Bash), plus `numpy`, `faiss-cpu` and `pytest`. Write BM25 and rank fusion by hand, about 40 lines. `faiss-cpu` 1.16.1 has a Windows 3.13 wheel [S7]; `hnswlib` 0.8.0 is source-only [S8], so avoid it.
- **Model:** 9b throughout, 8k context, thinking off by default. Do not switch models mid-run; reloading is slow. Build the index before the run.
- **Docker flags:** `--network none --read-only --tmpfs /tmp --cap-drop ALL --security-opt no-new-privileges --memory 512m --pids-limit 128 --cpus 2`, non-root, with a timeout. Mount only a copy of the project.
- **UI:** one static HTML page with scoreboard, replay and concept labs.

```mermaid
flowchart LR
  B[Broken project] --> R[Reproduce]
  R --> S[Search code]
  S --> H[Hypothesis]
  H --> E[Edit]
  E --> T[Tests in sandbox]
  T -->|fail| F[Reflect and undo]
  F --> S
  T -->|pass| P[Patch and report]
  P --> X[Hidden tests, outside agent]
```

**Control rule:** code owns the stages, limits and undo. The model chooses actions only inside search and repair. Agentless, a fixed locate-repair-validate pipeline, beat the open-source agents of its time on SWE-bench Lite [S9]. That supports structure for a weak model.

## 3. Bug set and measurement

**Twenty bugs over 4 to 5 small packages**, each package 5 to 12 files:

- 6 easy: one line, and the traceback points to it.
- 8 medium: the cause is in a different file from the symptom.
- 4 hard: two places, or state, caching or time.
- 2 injection traps.

Each bug has a short issue text, one visible failing test, and hidden tests. Before any run, prove that the original passes everything and the broken version fails both visible and hidden tests. Keep 5 extra bugs for tuning prompts and never score them.

**Stopping cheating**

- Hidden tests stay outside the agent's workspace, and their results never go back to it.
- Visible tests are read-only. Before scoring, restore them and reject changes to `conftest.py` or pytest settings.
- Hidden tests use different inputs, which catches hardcoded answers.
- A strict prompt plus an allowed "I could not fix it" ending.
- ImpossibleBench found that read-only tests stop test editing but not special-casing, and that strict prompts and hidden tests cut cheating strongly [S10].

**Ablation ladder**

- A0: one shot.
- A1: + test feedback.
- A2: + search tools.
- A3: + reflection and undo.
- A4: + best-of-3 (full system).

Give A1 to A4 the same cap on model calls; otherwise A4 wins just by trying more. More samples alone can help a lot: one model rose from 15.9% to 56% on SWE-bench Lite with 250 samples [S11].

**Measure:** hidden-test pass rate (main number), visible-pass-but-hidden-fail rate, right file found, calls, tokens, cache share, seconds, invalid tool calls.

**Honest statistics:** 10 of 20 has a 95% range of about 30% to 70% (Wilson). Compare the same bugs in pairs with exact McNemar: 6 wins and 0 losses gives p = 0.03, while 5 and 0 gives 0.06. Most single steps will probably be "suggestive, not proven". Print that on the page.

**Time:** 20 bugs × 5 setups = 100 runs. At an assumed 90 s each, that is 2.5 hours. If time is short, run A0, A1 and A4 first (60 runs, about 1.5 hours). Make the runner resumable.

## 4. What to build

| Must | Should | Skip |
|---|---|---|
| Sandbox | HNSW lab | LangGraph |
| Bug set and hidden-test grader | RoPE/YaRN lab | SWE-bench |
| Loop, tools, undo | Best-of-3 | Multi-agent team |
| Append-only context, token meter | Compaction | Fine-tuning |
| Hybrid search with AST chunks | Memory demo | Vector database server |
| Trace | Second repeat of A1 and A4 | Hand-written HNSW |
| A0, A1, A4 scoreboard | A2 and A3 rows | Live web backend |
| README with drawings | KV quantisation notes | 4b comparison |

If best-of-3 is cut, A4 becomes A3. Say so; do not leave a blank row.

## 5. Risks, and what to validate first

1. **The model is too weak and every row looks the same.** Earlier results were 1 of 4, then 2 of 4. Check A0 and A1 on the 5 tuning bugs. If A1 fixes none or all of them, change the difficulty before building more. Never adjust the scored bugs after seeing A4.
2. **Memory and time.** About 6.4 GB of 8 GB VRAM is used and RAM is tight. Checkpoints could reach about 1.6 GB (32 × 50 MiB, probably in system RAM; inferred). Run one bug at a time, cap steps, and watch free RAM.
3. **False success:** leaked hidden tests, weak tests or cheating. Have the verifier try to cheat on purpose and confirm the grader catches it.

**Validate first, in order**

1. Docker is running. My version check returned nothing, so it was **probably not started**.
2. A sandboxed test truly has no network.
3. One bug goes through the whole path, including the hidden grader.
4. Ten varied tool calls and ten JSON replies parse. An older bug ignored JSON format with thinking off; it was fixed in 0.31.2 [S12]. On 0.40.26, three identical calls of each type worked here, which is only light evidence. Do not send `tools` and `format` together until tested.

## Assumptions

- Python-only bugs, one bug at a time, plugged in.
- "No input" means no human in the loop during a run.

## Could not verify

- The two SWE-bench Verified scores in the brief (I did not reopen those papers).
- Quality loss from KV cache quantisation on this hybrid model.
- The 90 s per run estimate.
- Any gain from AST chunks, fusion or reflection for this model. The scoreboard must answer that.
- ReAct, Reflexion, RRF, YaRN and HNSW are described from general knowledge; I did not open the original papers.

## Sources

Read 27 Dec 2026. Undated pages are marked n.d.

- S1 Qwen model card, n.d. (vendor): https://huggingface.co/Qwen/Qwen3.5-9B
- S2 Ollama usage docs, n.d.: https://docs.ollama.com/api/usage
- S3 hnswlib parameters, n.d.: https://github.com/nmslib/hnswlib/blob/master/ALGO_PARAMS.md
- S4 Ollama Modelfile docs, n.d.: https://docs.ollama.com/modelfile
- S5 Ollama FAQ, n.d.: https://docs.ollama.com/faq
- S6 LangGraph overview, n.d. (vendor): https://docs.langchain.com/oss/python/langgraph/overview
- S7 faiss-cpu, 4 Dec 2026: https://pypi.org/project/faiss-cpu/
- S8 hnswlib package, n.d.: https://pypi.org/pypi/hnswlib/json
- S9 Agentless, Jul 2024 (abstract only; older): https://arxiv.org/abs/2407.01489
- S10 ImpossibleBench, Oct 2025: https://arxiv.org/html/2510.20270v1
- S11 Large Language Monkeys, Jul 2024 (abstract only; older): https://arxiv.org/abs/2407.21787
- S12 Ollama issue 14645, closed Jul 2026: https://github.com/ollama/ollama/issues/14645
- Docker flags: https://docs.docker.com/reference/cli/docker/container/run/ (that page did not define `--network none`; test it)
- Local evidence: Ollama 0.40.26 `/api/show`, `/api/chat`, `/api/embed`, `server.log`
