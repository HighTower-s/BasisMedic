<p align="center">
  <img src="assets/logo.svg" alt="BasisMedic" width="140" />
</p>

<h1 align="center"><img src="assets/logo.svg" alt="" width="34" align="absmiddle" /> BasisMedic</h1>

<p align="center"><i>Paste a log, get a verified answer — never a guess.</i></p>

<p align="center">
  <img src="https://img.shields.io/badge/version-v1-FF4E45" alt="version v1">
  <img src="https://img.shields.io/github/last-commit/HighTower-s/BasisMedic?color=111114" alt="last commit">
  <br>
  <img src="https://img.shields.io/badge/python-3.12-3776AB?logo=python&logoColor=white" alt="python">
  <img src="https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white" alt="fastapi">
  <img src="https://img.shields.io/badge/Next.js-111114?logo=next.js&logoColor=white" alt="next.js">
</p>

<p align="center"><a href="README.en.md">🇹🇭 ภาษาไทย</a> &middot; 🇬🇧 English</p>

---

> [!IMPORTANT]
> **Course project — and the chat model behind it has changed.**
> BasisMedic was built solo for *Building Large Language Model Powered Applications* at KMITL.
> Chat originally ran on `gemma-4-E4B-it` through the course LLM proxy. That course has ended and
> its API key no longer works, so chat now runs on `gemini-flash-lite-latest` (Google AI Studio).
> **Embeddings were deliberately left on the original `bge-m3` gateway, so the committed index and
> every retrieval number are unchanged.** The end-to-end numbers were re-measured on the new model,
> and both versions are kept side by side in [Results](#results-test-split-post-gate-headline-configuration).

> [!NOTE]
> **Latest update — n8n automation workflow.**
> An n8n workflow now picks up incoming incident emails, sends each log to the triage API, replies
> with the verified report, and routes out-of-scope cases to a Google Sheet for human review instead
> of answering them. Running 11 real emails through it exposed a false-refusal bug: the agent's
> self-written query scored dense 0.570 against the 0.60 relevance floor, while the full log scores
> 0.714. Two lines fixed it, and end-to-end category accuracy went from 0.567 to 0.767 — the trace
> is in [What changed between v1 and v2](#what-changed-between-v1-and-v2). The workflow itself runs
> locally; see the walkthrough below.

https://github.com/user-attachments/assets/91bcb398-a18b-4eb0-ad60-700fec455f99

<p align="center"><b>Web Demo:</b> <a href="https://basis-medic.vercel.app/">BasisMedic Web App</a></p>

<br>

<p align="center"><b>Automation walkthrough</b><br>
<sub>An incident email arrives, the workflow triages it and replies with a verified report —<br>
and an out-of-scope email is logged for a human instead of being answered.</sub></p>

https://github.com/user-attachments/assets/b576e54f-1be4-4edc-990c-c9a2073ff79a

<p align="center">
<sub>Compressed to fit GitHub's upload limit — <a href="https://youtu.be/BXJFIf49Iw4">watch it in full quality on YouTube</a>.</sub><br>
<sub>The n8n workflow runs locally rather than on a hosted instance: an always-on automation host is a
recurring cost this student project does not justify.<br>Everything it calls — the triage API and the
web UI — is deployed and public.</sub>
</p>

<br>

A measured, evaluated RAG + agent system that triages SAP Basis incidents. Paste an error log and
get back a validated structured result — incident category, transaction codes to open in order,
step-by-step checks, and citations — or an explicit "nothing relevant" refusal. Every citation and
every T-code is verified by code against real evidence, never trusted from the model. This
repository covers Features 1 and 2 of 3 for a university capstone project (*Building LLM-Powered
Applications*):

- **Feature 1** — the runbook corpus, the labelled evaluation set, and measured hybrid retrieval
  (`search()`).
- **Feature 2** — the triage agent: a bounded tool-calling loop built on top of `search()`,
  producing a verified structured `TriageResult`, measured end-to-end against named baselines.
- **Feature 3** — a FastAPI edge (`app/api.py`) and a Next.js web UI (`web/`): a landing page and a
  triage chat interface, calling the same verified pipeline as the CLI.

## Why

A triage assistant that is confidently wrong is worse than one that says "I don't know" — a
plausible-sounding but wrong T-code sequence, acted on at 2am, is the worst possible output. This
project exists to prove the retrieval underneath that assistant actually works, honestly measured
against named baselines, before any language model ever touches the data — governed by three
principles: Evaluation-First, Honest Reporting, Grounded Answers Only.

## Setup

```bash
uv sync
cp .env.example .env        # Windows: copy .env.example .env
```

Chat and embeddings are configured independently, because they currently live on different
gateways (see Results):

- `EMBED_BASE_URL` / `EMBED_API_KEY` / `EMBED_MODEL` — must serve `bge-m3`, the model the
  committed index was built with. Changing it means rebuilding `data/index/` and re-running
  every retrieval experiment.
- `CHAT_BASE_URL` / `CHAT_API_KEY` / `CHAT_MODEL` — any OpenAI-compatible endpoint whose model
  supports native tool calling (the agent loop needs it).
- Both fall back to `OPENAI_BASE_URL` / `OPENAI_API_KEY` when unset, so a single-gateway setup
  still works with no extra configuration.
- `bm25` mode needs no key at all.

`DAILY_CHAT_LIMIT` / `DAILY_EMBED_LIMIT` cap how many *uncached* gateway calls this project will
make per day (counted in `data/usage.json`, git-ignored). A cache hit is free and never counted,
so re-running the eval harness costs nothing. Exceeding the cap raises rather than quietly
spending a shared or free-tier key; the API edge maps it to HTTP 429.

## Build the index

```bash
uv run python -m app.cli ingest --strategy fixed     # with embeddings (needs OPENAI_API_KEY)
uv run python -m app.cli ingest --strategy fixed --no-embed   # bm25-only, no network
```

Rebuilding is atomic — a failed build (e.g. gateway down mid-embed) leaves the previous index
intact. Embeddings are cached on disk (`data/cache/`, git-ignored) keyed by content, so a rebuild
with no corpus changes costs zero gateway calls.

## Search

```bash
uv run python -m app.cli search --file examples/tsv_dump.log --mode hybrid
uv run python -m app.cli search "paste a log or free-text description here"
uv run python -m app.cli search --file examples/hana_disk_full.log --mode hybrid   # explicit refusal
```

`--mode` is `bm25` (no network), `dense`, or `hybrid` (default). A result that clears the
relevance floor returns up to 3 hits, each with a `doc_id#section` address that resolves to real
corpus text. A log the corpus does not cover returns `NO_RELEVANT_RUNBOOK` with exit code 0 — a
correct refusal is a success, not an error.

## Triage (Feature 2)

```bash
uv run python -m app.cli triage --file examples/tsv_dump.log --show-trace
uv run python -m app.cli triage "paste a log here"
uv run python -m app.cli triage --file examples/hana_disk_full.log   # explicit refusal, forced in code
```

A native tool-calling loop (`search_runbook`, `lookup_tcode`; `MAX_STEPS=5`, read-only,
allow-listed) gathers evidence, then a no-tools formatter call produces a structured result with a
capped repair loop and a deterministic fallback on exhaustion. Before the result is returned:
every citation is checked against evidence actually retrieved that request (a fabricated one is
dropped), every T-code is checked against the allow-list (an unverified one is flagged, not
silently trusted), and if retrieval found nothing at all the category is forced to `out_of_scope`
in code — never left for the model to decide. `--show-trace` prints every tool call made, to
stderr, for diagnosing a surprising answer.

## Evaluate

```bash
uv run python -m eval.run_all
```

Single command, zero arguments by design (the experiment matrix lives in code, so a committed
number always corresponds to a committed matrix). Runs, in order:

- **E1** — naive fixed-800/150 chunking vs section-aligned chunking, pre-gate, winner chosen from
  the **dev split only**
- **E2** — bm25 vs dense vs hybrid on E1's winner, pre-gate, against two named baselines
- **E3** — a `MIN_SCORE` sweep on the **dev split only** (mechanically refuses to touch the test
  set — `sweep_min_score("test")` raises)
- the **headline** test-set result at the chosen floor, post-gate
- **E4** — the full triage agent vs two named baselines (`E-NoRAG`: no retrieval at all;
  `E-ClassicRAG`: one non-agentic search, no loop), end-to-end, all through the identical
  verification pipeline
- `eval/results/failures.jsonl` — every wrong/fallback/unverified case, retrieval- and
  agent-level, each with a failure type

Every number is written to `eval/results/*.json` next to the exact config that produced it
(`corpus_sha`, `git_commit`, mode, chunk strategy/`k`/`min_score` for retrieval, `max_steps`/
`repair_attempts`/`chat_model` for the agent). Run it twice — both the retrieval and the agent's
verification-level outcomes are byte-identical, the agent via a content-addressed chat-completion
cache (`data/chat_cache/`, git-ignored) mirroring the embedding cache.

## Results (test split, post-gate, headline configuration)

> **The chat model changed mid-project, and the agent was fixed after it.** The original numbers
> were produced with `gemma-4-E4B-it` on the course LLM gateway; that gateway's chat endpoint now
> returns `500 Connection error`, so the running system serves chat from Google AI Studio
> (`gemini-flash-lite-latest`). **Embeddings were deliberately left on the original `bge-m3`
> gateway, so the committed index is unchanged and every *retrieval* number — recall@3, MRR, the
> `MIN_SCORE` sweep, the E1/E2 baselines — is unaffected and describes the system as it runs
> today.** The *end-to-end* E4 numbers were re-measured on the new model; both versions are kept
> below, and §"What changed between v1 and v2" says plainly what can and cannot be concluded from
> the difference.

Full tables with deltas against baselines, the dev sweep, per-difficulty slices, the verdict, and
Limitations: **[`eval/results/results.md`](eval/results/results.md)**. Headline numbers as last
measured:

| metric | value |
|---|---|
| mode / chunking / min_score | `hybrid` / `fixed` / `0.60` (all three measured, not guessed — see results.md) |
| recall@3 (post-gate) | 0.808 |
| MRR (post-gate) | 0.788 |
| out-of-scope gate accuracy | 1.000 |
| false refusal rate | 0.154 |

Pre-gate, hybrid beats both named baselines on the test split (0.962 recall@3 vs R-BM25's 0.846
and R-Dense-naive's 0.942). The 0.60 relevance floor — chosen from the dev sweep, not guessed — is
what correctly refuses out-of-scope queries (verified against a HANA log-volume alert that an
earlier, unvalidated 0.40 default let through); it costs a 0.154 false-refusal rate on in-scope
hard cases with no exact error code, reported rather than hidden.

### End-to-end (Feature 2, test split, n=30)

**v1 — chat model `gemma-4-E4B-it`, agent gives up after one failed search**
(archived verbatim in [`eval/results_gemma-4-E4B-it/`](eval/results_gemma-4-E4B-it/))

| config | category_accuracy | tcode_recall | unverified_claim_rate | valid_output_rate |
|---|---|---|---|---|
| E-NoRAG (no retrieval) | 0.600 | 0.154 | 0.767 | 0.933 |
| E-ClassicRAG (one search, no loop) | 0.700 | 0.442 | 0.767 | 1.000 |
| **agent** (full bounded loop) | 0.567 | 0.365 | 0.467 | 0.967 |

**v2 — chat model `gemini-flash-lite-latest`, agent retries with the full log before refusing**
(current, in [`eval/results/results.md`](eval/results/results.md))

| config | category_accuracy | tcode_recall | unverified_claim_rate | valid_output_rate |
|---|---|---|---|---|
| E-NoRAG (no retrieval) | 0.800 | 0.115 | 0.033 | 1.000 |
| E-ClassicRAG (one search, no loop) | 0.733 | 0.462 | 0.033 | 1.000 |
| **agent** (full bounded loop) | 0.767 | 0.442 | 0.033 | 1.000 |

**Stated plainly, not reframed**: the agent still does not beat every baseline. In v2 it passes
`E-ClassicRAG` on category accuracy (0.767 vs 0.733) while matching its T-code recall, but
`E-NoRAG` is higher still at 0.800 — a model that has read a lot of SAP documentation in
pre-training often names the right category with no retrieval at all. What it cannot do is cite a
procedure: `E-NoRAG`'s T-code recall is **0.115 against the agent's 0.442**, so its right answers
are right in the headline and empty underneath. That gap is the case for retrieval here, and it is
the number the agent is actually optimising.

#### What changed between v1 and v2

**Two variables moved at once — the chat model *and* the agent — so the v1→v2 delta cannot be
attributed to either alone.** The course gateway died, so re-measuring v1's model was not an
option. Saying which half caused what would be a guess, and this project does not report guesses as
results.

One half *is* isolated, by a separate before/after on the same model. Tracing the six test cases
the v1 agent lost to `E-ClassicRAG` showed one mechanism in all six: the agent returned
`out_of_scope` because the query *it wrote itself* retrieved nothing, while the normalized-log
query the code builds retrieved the right runbook at rank 1. On `t03` it searched
`"out-of-memory message"` → 0.509 against the 0.60 floor.

Running 11 incident emails end-to-end through the deployed system (n8n → API) reproduced it live on
`gemini-flash-lite-latest`: **4 of 11 were refused as `out_of_scope` although a runbook covered each
one.** The RFC case is representative — the agent searched `"connection closed (no data)"`
(dense 0.570, below the floor) when the full log scores 0.714 and puts `rfc_connection_failed` at
rank 1. The fix is two lines: `search_runbook` now answers a miss by telling the model to retry with
the full `<log>` verbatim, and the system prompt refuses only after *that* search also misses. Same
model, same index, same 4 logs re-run: **4/4 correct**, all `confidence: high`, each citing its
runbook.

The deeper point is unchanged from v1 — letting the model invent a query from scratch, rather than
seeding it with the one the code already builds, was a design mistake. The retry makes it
recoverable; it does not make it right. Seeding the first search with the normalized log is the
next experiment.

## Search latency (SC-013)

Measured on the author's machine, `--mode hybrid` (one query-embedding round trip to the gateway,
dominating the cost): **typically 1.4–1.5 s**, comfortably under the 3 s interactive target. One
outlier of 7.2 s was observed during a slow gateway response — reported here rather than
smoothed over, since it is a real, if infrequent, latency tail the gateway can produce.
`--mode bm25` has no network call and is dominated by Python/`uv` startup (~2.1 s cold), not by
search itself.

## Limitations

- All eval-case logs are **synthetic**, written to resemble real SAP Basis error formats.
- The corpus covers 16 runbooks across 8 incident categories only; anything outside that scope has
  no chance of a correct answer regardless of retrieval quality.
- Single-author bias in both the runbooks and the eval-case labels.
- The BM25 tokenizer (`[A-Za-z0-9_/]+`) cannot segment Thai text — Thai queries are carried
  entirely by the dense/embedding side.
- An *omitted* citation is still not flagged as a failure mode of its own, only a fabricated one
  (which is reliably caught and dropped). On `gemma-4-E4B-it` this mattered a great deal — its
  `unverified_claim_rate` was 0.767 — and on `gemini-flash-lite-latest` it falls to 0.033 across
  all three configs; the measurement gap is unchanged, the model simply walks into it less often.
- `gemini-flash-lite-latest` is a moving alias, so v2's end-to-end numbers are not reproducible
  across months the way the retrieval numbers (pinned index, pinned `bge-m3`) are.
- A log describing two simultaneous problems gets one category — the schema has no multi-label
  support; handled without crashing, reported as a known finding (spec SC-010), not hidden.

Full detail: [`eval/results/results.md`](eval/results/results.md) § Limitations.

## Web UI (Feature 3)

```bash
uv sync --extra api
uv run uvicorn app.api:app --port 8000          # terminal 1 — backend
cd web && npm install && npm run dev             # terminal 2 — http://localhost:3000
```

The Next.js dev server proxies `/api/*` to the FastAPI backend on `:8000` (same-origin, no CORS —
see `web/next.config.ts`). `/` is the landing page, `/triage` is the chat interface; both call the
same verified `triage()` pipeline the CLI uses.

### Deploying (Render + Vercel)

Backend and frontend deploy separately, on different origins — unlike local dev they can't share
`localhost`, so two things bridge the gap: `API_BASE_URL` (frontend → backend) and `ALLOWED_ORIGINS`
(backend's CORS allow-list, since the frontend now calls a different origin instead of same-origin
through the dev proxy).

**1. Backend on Render** — `render.yaml` at the repo root is a ready-to-use blueprint
(New → Blueprint → pick this repo). Set these env vars in the Render dashboard after it's created:
- `OPENAI_API_KEY`, `OPENAI_BASE_URL` — same values as your local `.env`
- `ALLOWED_ORIGINS` — the Vercel URL from step 2 (set after step 2, once you know it; Render
  redeploys automatically on env var changes)

Note the backend's `https://<name>.onrender.com` URL once it's live.

**2. Frontend on Vercel** — New Project → import this repo → set **Root Directory** to `web`. Add
one env var before the first deploy:
- `API_BASE_URL` — the Render URL from step 1 (e.g. `https://basismedic-api.onrender.com`)

**3. Close the loop** — go back to Render and set `ALLOWED_ORIGINS` to the Vercel URL (e.g.
`https://basismedic.vercel.app`), comma-separated if you have more than one (e.g. a preview URL).

Free-tier Render services spin down on idle — the first request after a quiet period can take
10–30s while it wakes up; this is expected, not a bug.

## Project layout

```
app/            config, llm (chat + embed, the only gateway caller), normalize, cli, api (Feature 3 edge),
                retrieval/ (Feature 1), agent/ (Feature 2: tools, loop, formatter, verify, fallback),
                triage_service.py (Feature 2 service entry point)
data/           runbooks/, tcodes.json, index/ (generated, committed), cache/ + chat_cache/ (generated, ignored)
eval/           cases_dev.jsonl, cases_test.jsonl, schema, metrics, run_retrieval, run_e2e, run_all, results/
examples/       sample logs for the commands above (never runbook text)
tests/          offline, gateway mocked — uv run pytest
web/            Next.js app (landing page + triage chat), consumes app/api.py
```

## Out of scope

Multi-turn conversation, connecting to a live SAP system, and executing any fix.
