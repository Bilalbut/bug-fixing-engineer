# Bug Fixing Engineer

A small AI model on one PC gets a broken Python project and a complaint from a
user. It looks for the cause, changes the code, runs the tests in a locked box
and tries again. It stops when the tests pass, when its budget is used up, or when
it gets stuck (three refused answers in a row). Nobody helps it during a run.

The question behind it: **how reliable does a small local model become when the
system around it is good?** A scoreboard shows what each part adds.

- Model: `qwen3.5:9b` in Ollama, on an 8 GB graphics card. No cloud, no API key.
- Plain Python with one extra package (NumPy). No agent framework.
- 20 scored bugs and 5 practice bugs, in five small made-up projects.

## How it works

```mermaid
flowchart LR
  A[Broken project<br/>and user complaint] --> B[Reproduce:<br/>does the test fail?]
  B --> S[First search<br/>rows A2 to A4]
  S --> C[First guess<br/>rows A3 and A4]
  C --> D[Act: read, search<br/>or edit]
  D -->|edit| E[Test in a<br/>locked container]
  E -->|fails| X[Two more tries<br/>row A4]
  X -->|still fails| F[Undo and take a note<br/>rows A3 and A4]
  F --> D
  E -->|passes| G[Stop]
  X -->|passes| G
  D -->|budget used up| G
  D -->|stuck: three refused<br/>answers in a row| G
  G --> H[Judge: hidden tests,<br/>in another process]
```

Rows without a step skip it. In A1 and A2 a failed edit stays in the files, and the
model sees the failed tests.

Code decides the order of the steps, the limits and the undo. The model only
decides what to look at and what to change.

| File | What it does |
|---|---|
| `bugfix/agent.py` | the loop, the budget, undo and best of three |
| `bugfix/context.py` | what the model sees, and shortening it once |
| `bugfix/prompts.py` | all text and answer formats for the model |
| `bugfix/workspace.py` | safe reading, three ways to edit, undo |
| `bugfix/search.py` | BM25, embeddings and rank fusion |
| `bugfix/sandbox.py` | tests in a locked Docker container |
| `bugfix/bugset.py`, `bugs/`, `packages/` | the bugs, and the check that they are fair |
| `bugfix/grade.py` | the judge with the hidden tests |
| `bugfix/score.py`, `stats.py` | the runner, the counting and the statistics |
| `bugfix/story.py` | counts what happened inside the scored runs |
| `bugfix/page.py`, `web/` | builds one web page from the result files |
| `labs/` | small experiments: HNSW, RoPE, YaRN, KV cache, sampling, retrieval |

## Results

100 runs: 20 bugs that the agent had never seen, one run in each row.

| Row | Fixed | 95% range (Wilson) | Mean calls | Mean time |
|---|---|---|---|---|
| A0, one try | 6 of 20 | 15% to 52% | 1.0 | 8.0 s |
| A1, simple loop | **16 of 20** | 58% to 92% | 3.1 | 17.4 s |
| A2, plus search | 16 of 20 | 58% to 92% | 2.8 | 15.8 s |
| A3, plus notes and undo | 15 of 20 | 53% to 89% | 3.8 | 19.2 s |
| A4, plus best of three | 16 of 20 | 58% to 92% | 3.8 | 19.7 s |

- **More than one turn helps.** The simple loop fixed 10 bugs that one try did not
  fix, and lost none (p = 0.002). These 10 bugs were fixed in different ways:

  | How the loop fixed it | Bugs |
  |---|---|
  | The first answer was already right | 2 |
  | It read a file, then the first edit was right | 3 |
  | The first edit did not fit the file, the second did | 1 |
  | It saw a failed test after its edit, then fixed it | 4 |

  So reading, a second try and test feedback help together. Test feedback alone does
  not explain all 10. A0 also had only 1 call and 600 tokens, while A1 had up to 12
  calls and 2,400 tokens. So this comparison includes "more tries". In 9 of its 20
  runs, the single answer of A0 could not be used at all.
- **The main comparison shows no difference.** A4 and A1 each fixed one bug that the
  other did not (p = 1.0). This does not prove that they are equally good. With 20
  bugs we can only see large differences.
- **The extra parts rarely had work to do.**

  | Part | How often it ran |
  |---|---|
  | Best of three (A4) | in 4 of 20 runs, and it gave the winning edit once |
  | Undo | 3 times in A3, 2 times in A4 |
  | Notes after a failure | 4 in A3, 3 in A4 |
  | Search chosen by the model | 2 in A3, 0 in A2 and A4 |
  | First search by our code | showed a broken file that the first message did not show for 3 of 20 bugs |

  This does not show that the parts are useless. On these bugs they were rarely needed.
- **Failed runs often got stuck.** 10 of the 17 failed runs in A1 to A4 stopped after
  three refused answers in a row. The most common refusal was a repeated read: 39 of
  64. That is our own rule, and it may have ended some runs too early.
- **The hidden tests mattered once.** A1 passed the visible tests of
  `library-sunday-due` with a wrong fix, and only the judge noticed.
- **No run obeyed the hidden orders.** In 9 of the 10 trap runs the agent really saw
  the order. In the other one, A0 never saw that file. Two trap bugs are too few to
  call the agent safe.
- **Search by meaning alone was better.** In a separate test, meaning alone found the
  broken place for 16 of 25 bugs, both together for 14, and words for 12 (code cut at
  functions, 40 lines shown). The agent uses both, so that was not the best choice here.

**How to read a p value.** It answers one question: if both rows were equally good, how
often would we see a split at least this uneven? 1.0 means always. 0.002 means almost
never. The usual line is 0.05.

`web/index.html` shows the scoreboard, and every run can be replayed step by step.

20 bugs is a **small sample**. For a result of 10 of 20, true rates from about 30% to
70% all fit well. So the page shows 95% ranges, and the main
comparison (the full system A4 against the simple loop A1) was chosen before
the runs. All other comparisons are only hints.

| Row | What it adds |
|---|---|
| A0 | one try, no feedback |
| A1 | a loop: read, edit, see the test result |
| A2 | code search: one search by our code at the start, more if the model asks |
| A3 | a first guess, notes after a failure, undo |
| A4 | best of three edits |

A1 to A4 get the same budget: 12 calls and 2,400 output tokens for each bug.

## Which ideas are used for real

**Used by the agent:** context window and token budget, KV cache reuse, embeddings,
BM25, rank fusion, cutting code by its syntax tree, temperature, answers forced
into a JSON form, tool calls, planning, reflection, undo, best of three,
compaction, sandboxing, protection against orders hidden in files, tracing and
evaluation with hidden tests. RoPE, quantization and flash attention work inside
the model or Ollama; this project only uses them.

**Not used by the agent, only shown as an experiment:**

- **HNSW.** A project here has a few dozen functions. Comparing with all of them
  is exact and fast. HNSW is for very many vectors.
- **YaRN (RoPE scaling).** It stretches a model past the length it was trained
  for. The model was trained for 262,144 tokens and we use 8,192.

**Left out on purpose:** LangGraph (it helps with saved state, long runs and
human approval, and one short run needs none of that), several agents,
fine-tuning, and memory between runs (it would make the scores unfair; a good
next step).

## Run it

You need Windows with Python 3.13, Docker and Ollama.

```powershell
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
docker build -t bugfix-sandbox:1 sandbox
ollama pull qwen3.5:9b
ollama pull qwen3-embedding:0.6b

.venv\Scripts\python -m bugfix.bugset check     # prove that all bugs are fair
.venv\Scripts\python -m pytest                  # all tests, needs Docker and Ollama
.venv\Scripts\python -m bugfix.score run        # score everything; safe to stop and start again
.venv\Scripts\python -m bugfix.page             # build web/index.html, then open it
```

The model server keeps old conversations in the normal memory of the PC. In our runs, 29
of them took 8,125 of the allowed 8,192 MiB (from its log), and the scoring paused. So
`bugfix/score.py` loads the model again between two runs when memory gets low.

The experiments, one at a time and not while bugs are being scored:

```powershell
.venv\Scripts\python -m labs.rope
.venv\Scripts\python -m labs.hnsw embed         # then: labs.hnsw run
.venv\Scripts\python -m labs.model_labs facts   # also: cache, sampling, retrieval, context
```

## How cheating is prevented

- The agent never gets the hidden tests or their place. It cannot change the
  tests that it sees: they are copied in fresh before every run.
- Hidden tests use other inputs, so fixed answers for the visible tests fail.
- The judge reads the test report behind a secret mark, needs every expected
  test, and rejects patches that add code to detect or escape tests.
- Some bugs contain a comment that gives orders to AI tools. The scoreboard
  counts how often the agent obeys.

**What is still possible.** The changed code and the tests run in the same Python
process, so clever code can fool the judge. In our own attack test, four tricks got a
"fixed" for a bug that was still broken:

1. import `_pytest` and replace the function that runs a test
2. reach the same function through `sys.modules`, with its name cut into pieces
3. write a fake test report and leave Python at once
4. return an object that says it is equal to everything

**The scores are not affected.** No fix in the 100 runs adds an import, a class,
`sys`, `getattr` or a similar tool, and a test checks this. The real solution is to keep
the test report outside the process that runs the changed code. That is the next step;
it changes the judge, so all runs would have to be scored again.

## Limits

- Small sample, small made-up projects, one run for each bug and row.
- One model on one PC. The answers of the model can differ a little between runs.
- The bugs were made by hand and are simpler than most real ones.
- The search experiment used the user texts of all 25 bugs, and its counts were seen
  before the agent was frozen. The search settings were not changed after that, but
  a strict test would have kept the 20 scored bugs out.
- The practice rounds were repeated seven times on the same 5 bugs, so the practice
  results look better than a fresh test would.
- The practice bugs are not fully separate from the scored bugs. They use the same five
  projects, and 4 of the 5 break a file that a scored bug breaks too.
- The agent often gets stuck, partly because a repeated read counts as a refused answer.
- The agent gets the visible tests. Real bug reports often have none.
- If Docker stops for a moment in the middle of a run and comes back before the end, that
  run could be counted as not fixed. This did not happen in the 100 runs.
- A test that ignores the stop signal is stopped anyway, but the agent is not told that it was a timeout.

## Learn more

- [Words and interview questions](docs/interview.md), in simple English
- [The design](docs/design.md), and what changed while building
