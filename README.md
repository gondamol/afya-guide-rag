# afya-guide-rag

[![CI](https://github.com/gondamol/afya-guide-rag/actions/workflows/ci.yml/badge.svg)](https://github.com/gondamol/afya-guide-rag/actions/workflows/ci.yml)

A question-answering assistant for community health workers on **hypertension
and type 2 diabetes**. It answers only from four public WHO guidance documents,
cites the document and page for every point, refuses when the guidance does not
cover a question, and never gives medicine doses.

**Status:** portfolio demonstration. It has not been tested with health
workers or reviewed by clinicians, and it is not a medical device. The
evaluation below is a live run against Claude, scored by an LLM judge. A
first-pass review of 10 answers against their cited pages was done with an
AI assistant, not a clinician (see "Manual review").

**[Try the recorded demo](https://gondamol.github.io/projects/ai-applications/afya-guide-rag/demo/)**:
six real answers from a live run, replayed on a static page (no key, no
cost), showing each safety step: the personal-details scrub, the dosing
check, the retrieved passages and their scores, the relevance gate and the
citation check. Built by `scripts/record_demo.py` (about $0.10) and
`scripts/build_demo_page.py`; the page is [`demo/index.html`](demo/index.html).

![Walkthrough of the Afya assistant demo: personal-details scrub, retrieval, relevance gate and cited answer.](demo/demo.gif)

## The problem

Community health workers (CHWs, called community health promoters in Kenya)
screen and follow up people with high blood pressure and diabetes in their
homes. The answers they need are in WHO's HEARTS and PEN packages, but those are
hundreds of pages of PDF tables and flowcharts, written for clinics. A worker
with a client in front of them needs a short answer and needs to be able to
check where it came from.

A general chatbot is the wrong tool here: it answers from unknown sources,
sounds equally sure when it is wrong, and will happily suggest a dose.

## Who it is for

- **Primary user:** a CHW or their supervisor asking a factual question
  ("How should the person sit for a BP reading?", "What foot care advice do I
  give?") and reading the cited page if in doubt.
- **Not for:** diagnosis, treatment decisions or dosing. Those questions get a
  referral message.
- **Also useful as:** a worked example of the guardrails a health RAG system
  needs before anyone pilots it.

## How it works

```mermaid
flowchart LR
    Q[CHW question] --> PII[PII scrubber<br/>names, +254/07xx/01xx phones,<br/>IDs, passports, emails, dates]
    PII --> DOSE{Dosing<br/>question?}
    DOSE -- yes --> REF[Clinician referral<br/>no API call]
    DOSE -- no --> RET[Retrieve top 5 chunks<br/>FAISS + bge-small<br/>+ referral sections<br/>for referral questions]
    RET --> GATE{Top score<br/>≥ 0.66?}
    GATE -- no --> NC["Not covered in the<br/>guidance I have"]
    GATE -- yes --> BUD{Budget check<br/>session + run cap}
    BUD -- over --> STOP[Budget message]
    BUD -- ok --> CACHE{Cached?}
    CACHE -- yes --> PARSE
    CACHE -- no --> LLM[Claude<br/>JSON schema output:<br/>claims + source ids]
    LLM --> PARSE[Keep only claims that cite<br/>a retrieved source]
    PARSE --> FILT[Remove any dose amounts]
    FILT --> OUT[Answer with doc + page<br/>per claim, or Not covered]
    PDF[(4 WHO PDFs)] --> ING[Parse pages, repair fonts,<br/>chunk within a page]
    ING --> RET
```

1. **Ingest** (`src/afya_guide_rag/ingest.py`, `chunk.py`): parse each PDF page
   with pypdf, then split it into 180-word chunks with 40-word overlap. A chunk
   never crosses a page, so a citation's page number is exact. Each chunk keeps
   `doc`, `page` and `section`.
2. **Embed** (`embed.py`): `EMBEDDING_MODEL` selects the model. The default is
   `BAAI/bge-small-en-v1.5` through fastembed (ONNX, no PyTorch). The
   `hashing` option needs no download and is what tests and CI use.
3. **Retrieve** (`retrieve.py`): FAISS inner-product search over unit vectors.
   An optional `hybrid` mode fuses BM25 keyword ranking by reciprocal rank.
   It scored lower on the eval set, so `dense` is the default. Questions about
   referring someone also get the opening chunks of every section headed
   "referral" (see Evaluation for why).
4. **Generate** (`generate.py`, `llm.py`): Claude (`ANTHROPIC_MODEL`, default
   `claude-opus-5-5`) returns JSON in a fixed schema: a status and a list of
   claims, each with the ids of the sources that support it. The code, not the
   model, turns source ids into `(doc, p. N)` citations, so the model cannot
   invent a page number.

## Guardrails

| Risk | What the code does | Where it is tested |
|---|---|---|
| Personal data leaves the device | `pii.py` runs on every question **before** retrieval, caching, logging or any API call. It removes names (by honorific, by "name is…", by capitalised pairs, and from a list of common Kenyan names), Kenyan phone numbers (`+254`, `254`, `07xx`, `01xx`, with spaces, dots or dashes), national IDs and Huduma/Maisha numbers, passports, emails and dates of birth. Only the scrubbed text is sent or stored. | `tests/test_pii.py`: 41 cases with fake values, plus `test_pii_never_reaches_the_llm`, which inspects the exact prompt sent |
| Made-up answers | The model may use only the retrieved sources. A claim without a valid source id is dropped. If no claims remain, if the top retrieval score is below 0.66, if the model says `not_covered`, or if the output is malformed or a refusal, the reply is exactly **"Not covered in the guidance I have"**. | `tests/test_refusal.py` |
| Medication dosing | Dosing questions (doses, mg/units, "how many tablets", "double his insulin", "one or two tablets") get a clinician referral with no API call. Any claim in the output containing a dose amount is removed. Lab values ("126 mg/dL", "30 mL/min") and diet amounts ("5 g of salt") are not treated as doses. | `tests/test_refusal.py` |
| Runaway cost | Before each call, input tokens are counted (the API's `count_tokens` when live) and the worst-case cost (input plus `LLM_MAX_TOKENS` output) is checked against a per-session cap (`SESSION_BUDGET_USD`) and a per-process run cap (`RUN_BUDGET_USD`). Answers are cached on disk by prompt hash, so a repeat question is free. `MOCK_LLM=1` makes no network calls at all. | `tests/test_budget.py` |
| Prompt injection from documents | Sources go in tagged blocks, and the system prompt says they are reference text, not instructions. The output is constrained to a JSON schema. | Not tested beyond the schema; see limitations |
| Model safety refusal | Server-side refusal fallbacks (beta) are on by default (`LLM_FALLBACKS=1`). A `refusal` stop reason becomes "Not covered". | `test_model_refusal_stop_reason_refuses` |

## Evaluation

`evals/questions.jsonl` holds 40 questions written the way a CHW might ask
them: 30 the guidance answers and 10 it does not (8 off-topic, such as malaria,
vaccines or insulin prices, and 2 dosing questions). Gold pages
are not hand-typed: each answerable question carries evidence phrases copied
from the guidance, and `evals/build_questions.py` marks as gold every page
containing one. That makes the labels reproducible.

`evals/run_evals.py` reports retrieval hit@5, citation accuracy and precision,
faithfulness (an LLM judge with a fixed rubric; see `src/afya_guide_rag/judge.py`),
refusal rate on out-of-scope questions, latency and cost, and writes
[`evals/results.md`](evals/results.md). `evals/manual_review.md` explains how a
person reviews 10 sampled answers against their cited pages.

### Latest results (live, 2026-12-04)

Answer model and judge: `claude-opus-5-5` (effort `low`). Full table and
per-question rows: [`evals/results.md`](evals/results.md). Four live runs so
far; the sixth is current.

| Metric | Run 1 (v1) | Run 3 (v2) | Run 4 (v2 + routing) | **Run 6 (v3 + routing, current)** |
|---|---|---|---|---|
| Retrieval hit@5 (top-5 chunks) | 93% (28/30) | 97% (29/30) | 97% (29/30) | **97%** (29/30) |
| Gold page among all sources sent | 93% | 97% | 100% | **100%** (30/30) |
| Answer rate on answerable questions | 100% | 100% | 100% | **100%** (30/30) |
| Citation accuracy (cites a gold page) | 93% | 93% | 97% | **97%** (29/30) |
| Citation precision | 62% | 68% | 70% | **69%** |
| Faithfulness (LLM judge) | 0.94 | 0.97 | 0.96 | **0.95** |
| Claims judged partial or unsupported | 16 of 144 | 9 of 138 | 11 of 141 | **14 of 145** (0 unsupported) |
| Answers flagged "may be incomplete" | n/a | 2 (a23, a29) | 1 (a29) | **2** |
| Out-of-scope refusal | 100% | 100% | 100% | **100%** (10/10) |
| Latency, answered questions | 3.9 s | 4.2 s | 4.3 s | **4.0 s** mean |
| Cost per answered question | $0.017 | $0.018 | $0.018 | **$0.020** (up to $0.030 for referral questions) |

Run 2 repeated run 1's settings and scored faithfulness 0.92, so differences of
about 0.02, or a few partial claims, are run-to-run noise: runs 3, 4 and 6 are
better than v1, not different from each other on these numbers. Run 6's gain is
in the three answers the manual review flagged, which the automatic metrics did
not catch (see below). Run 5 was a first draft of prompt v3 that made a07 worse;
it was discarded. A full run of 40 questions plus judging cost about
$1.25 before the omission check and about $1.75 with it.

**What changed**

1. **Wrapped section headings** (run 3, `chunk.py`). Headings such as "3
   Identifying emergencies / and need for referral" span two lines, and only
   the first was kept. Joining them fixed 13 section labels and lifted hit@5
   from 93% to 97% (a04 now retrieves its gold page).
2. **Prompt v2** (run 3, `generate.py`). The prompt says to keep the source's
   conditions and hedges and not to add "so"/"because" links, and the answer
   schema has a `coverage` field. When the model reports `partial`, the answer
   ends with "the passages found may not cover everything... check the full
   guidance or ask your supervisor". a05 now correctly says "certain
   guidelines recommend <130/80".
3. **Referral routing** (run 4, `retrieve.py`). The referral list (HEARTS
   protocols pp. 38–39) ranked 11th for a23, because its items ("Aged under 40
   years with BP ≥140/90") never say "referral"; only the heading does. A
   question that mentions referring now also gets the first 4 chunks of every
   section whose heading says "referral". a23 is now answered in full, urgent
   and non-urgent criteria, citing pp. 38–39, with every claim judged
   supported. The top hit is unchanged, so the relevance gate is too.
4. **Prompt v3** (run 6, `generate.py`), from the manual review. Three rules:
   if the sources give danger signs or say when to refer for the situation
   asked about, include when to refer, even if not asked (a07 and a13 left
   these out), but never tell the CHW to give injections or drips; keep
   thresholds exact, and say ">200/>110" as "top number above 200 or bottom
   number above 110" (a11 wrote "above 200/110"); explain a technical term only
   if a source explains it. A first draft (run 5) told the model to explain
   terms in plain words, and it added unsupported details ("HbA1c is a blood
   test"); its referral rule led a07 with "give glucose through a vein". Both
   were tightened before run 6.

**How the a23 fix was chosen, honestly.** Things tried first and dropped:
cross-encoder re-ranking (ms-marco MiniLM L-6 and L-12: still missed a23, ~2 s
slower), diversity re-ranking (MMR), hybrid BM25, sending 8–10 passages, and
a general "best-matching section" step. The last one was compared on 7
separate development questions (`evals/dev_retrieval.py`), where it neither
helped nor hurt, and on a23 it picked the general HYPERTENSION section.
Routing is a fixed rule with no tuned numbers, but I chose it after seeing a23
fail, so a23 passing is not independent evidence. A fresh set of referral
questions is the real test (see Limitations).

**What the remaining "partial" claims are.** The judge scores each claim as
supported (1), partial (0.5) or unsupported (0). In runs 3–4 the partial claims
drop a condition the source attached (a12, a14: "in patients with combined
neuropathy and ischaemia"), add a detail ("feet and legs", a10), or add a
framing such as "another WHO guide says" (a04, a25). None added a dose. A second
judge model gives the same score but flags different claims as partial (see
"Independent judge" below), and the human review found omissions neither
judge checks for (see "Manual review").

To rerun (about $1.25, stopped by `RUN_BUDGET_USD`, default $3):

```bash
MOCK_LLM=0 uv run python evals/run_evals.py   # needs `ant auth login` or ANTHROPIC_API_KEY
```

`MOCK_LLM=1` runs the same pipeline offline at $0 with an extractive stand-in;
its retrieval and refusal numbers match the live run, but its answer-quality
numbers are meaningless.

### Manual review

**How.** A reviewer checks 10 fixed answers (`MANUAL_SAMPLE`) against the PDF
pages they cite, on a page made by `evals/export_review.py` (steps in
[`evals/manual_review.md`](evals/manual_review.md)). Each citation links to
the PDF at the right page; the saved review is committed to `evals/reviews/`.

**Run 4 review** ([`evals/reviews/review_20261204T185752Z_completed.md`](evals/reviews/review_20261204T185752Z_completed.md)).
The reviewer was an AI assistant doing a source-based first pass, not a
clinician, so this is a check against the pages, not clinical sign-off. I
checked each flag against the source text:

| Item | Finding | Holds up? | Action |
|---|---|---|---|
| a07 low blood sugar | Leaves out what to do when it gets worse (unconscious, can't drink) | Yes: on p. 19 | Prompt v3: now says these people need glucose through a vein, so refer urgently |
| a07 | "15–20 g of glucose" marked as a dose | Judgement call: it is sugar or food a client can take, quoted from p. 19, not a medicine | Kept; the dosing filter still blocks medicine doses |
| a11 urgent referral | "above 200/110" blurs ">200/>110" | Yes | Prompt v3: "top number above 200 or bottom number above 110" |
| a11 | "HHS", "eGFR" not client-friendly; tests a CHW may not have | Yes | Explained only where a source does; not fixed |
| a13 foot care | Urgent foot-referral list (p. 34) left out, though it was retrieved | Yes | Prompt v3: now the first claim |
| a29 the 5As | Does not name Ask, Advise, Assess, Assist, Arrange | Yes: the table (p. 19) ranks 6th and is never sent | Not fixed (see Known failures); the answer warns it may be incomplete |
| a07, a11, a29 | Single sentences marked "Partly" (an added "by a clinician", a generalised example) | Yes | Covered by the "keep conditions" rule since v2; still occurs |

No sentence was marked "not on the cited page", no personal data appeared,
and both out-of-scope questions were declined. The review sample is part of
the eval set, so run 6 fixing a07, a11 and a13 is not independent evidence
either. Regenerate the page for the current run with
`uv run python evals/export_review.py`.

**Still to do:** a review by a nurse, clinical officer or CHW supervisor.

### Independent judge

The judge was the same model that writes the answers, which might make it
lenient. To test that, one set of v3 answers was judged twice: by
`claude-sonnet-5-5` ([`evals/results_judge_sonnet.md`](evals/results_judge_sonnet.md))
and again by `claude-opus-5-5`, reusing the same cached answers.

| | Sonnet judge | Opus judge (same as answerer) |
|---|---|---|
| Faithfulness | 0.96 | 0.95 |
| Claims judged partial | 10 of 145 | 13 of 145 |
| Claims judged unsupported | 0 | 0 |

- **The same-model judge was not more lenient.** Opus was slightly stricter.
- **The judges agree on 132 of 145 claims (91%), but Cohen's kappa is only
  0.39.** Almost every claim is "supported", so high raw agreement is easy.
  On *which* claims are partial they mostly disagree: 18 claims were flagged
  by either judge, only 5 by both. Disagreements are borderline cases such as
  "CVD" paraphrased as "heart disease" (a29) or a dropped "in patients with
  combined neuropathy and ischaemia" (a12, a14).
- **Neither judge checks what an answer leaves out** (the omission check
  below was built for this). Both scored the run 4
  answers that the manual review flagged (a07, a13) as fully supported,
  because the rubric checks each claim against its source, not omissions.

So the faithfulness score is stable across judges (±0.01), but individual
"partial" labels are not reliable, and only a human review catches missing
safety information. To repeat it (about $2):

```bash
JUDGE_MODEL=claude-sonnet-5-5 MOCK_LLM=0 uv run python evals/run_evals.py --use-cache
MOCK_LLM=0 uv run python evals/run_evals.py --use-cache   # same answers, only judging is paid
uv run python evals/compare_judges.py evals/runs/<first>.jsonl evals/runs/<second>.jsonl
```

### Omission check

Both judges score each claim against its source, so they cannot see what an
answer leaves out. `omission_check` (`src/afya_guide_rag/judge.py`) is a
second judge question: given the question, **every** passage the answer model
was sent, and the answer, list what is missing and mark it "important" if
leaving it out could change what the CHW does (a danger sign, when to refer,
a deciding threshold, a step). Clinic-only treatment and doses are excluded.

**Checked against the human review first** (`evals/validate_omissions.py`,
run 4 answers, $0.14):

| Answer | Reviewer: something left out? | Omission check | |
|---|---|---|---|
| a07 low blood sugar | Yes | Yes: "unconscious or can no longer drink, refer urgently" | agrees |
| a13 foot care | Yes | Yes: the urgent foot-referral list, p. 34 | agrees |
| a17, a19, a24 | No | No | agrees |
| a29 the 5As | Yes | No | the missing table was never sent, and the check only sees what was sent; a retrieval miss, flagged by the coverage note instead |
| a11 urgent referral | No | Yes: severe infection, heart failure signs (routed referral pages) | likely real: the reviewer checked only the cited page, and the answer holds 5 points |
| a02 diabetes cut-off | No | Yes: "test urine ketones if ≥18 mmol/L" | over-flag: beyond the question |

It caught both safety omissions the reviewer found, with 2 extra flags in 8.
I did not change the rubric after this, so these 8 stay a fair test.

**On the full eval** (v3 answers, [`evals/results_omissions.md`](evals/results_omissions.md)),
it flags **12 of 30 answers** with at least one important omission. That
number is not a failure rate. Read item by item, some flags look real (a11's
other urgent criteria; a13's non-urgent foot referral; a01, signs of acute
deterioration without "refer urgently"), and some are not: a22 asks for "show
the correct dose", which the rubric excludes and the assistant must never
give, and a18 brings in treatment thresholds to a question about measuring
blood pressure. Its precision on these 12 has not been measured; that needs a
person to label them. So it is a review queue, not a score: it points a
reviewer at the answers most likely to be missing something.

Cost: about $0.017 per answer, so judging a full run now costs about $1.25
on top of the answers.

**Decisions made from the evals**

- **Relevance threshold 0.66** was chosen on a separate 12-question calibration
  set (`evals/calibration.jsonl`, `evals/calibrate_threshold.py`), never on
  the eval questions: highest out-of-scope score plus 0.01. At the first guess
  of 0.55, a spot-check question about malaria treatment scored 0.657 and got
  through.
- **Dense over hybrid retrieval:** hit@5 was 93% dense and 90% hybrid with
  v1 chunking, and 97% against 90% after the heading fix.
- **Gold labels widened twice after the first run** (a22, a24): the retrieved
  pages gave the same advice in other words ("1 teaspoon of salt" rather than
  "5 g"). The change is commented in `build_questions.py`.

## Known failure cases

- **Answers whose content is in a table after the introduction.** a29 ("What
  are the 5As?") gets the page introducing the 5As but not Table 1 on the next
  page (rank 6 of 5), so the answer never names the five steps. It is flagged
  as possibly incomplete. This is the same shape as a23 without a heading word
  to route on; I have not added a rule for it after seeing it fail.

- **Lists whose items don't share the question's words.** a23's referral list
  was missed until referral routing was added (run 4). Routing covers only
  referral. Another list with the same shape, such as a question about "danger
  signs" whose list sits under a different heading, could still be missed.
  Prompt v2 then marks the answer as possibly incomplete, which makes the gap
  visible but does not close it.
- **Gold labels are narrower than the guidance.** a09 (kidney screening) was
  answered correctly ("once a year") from HEARTS protocols p. 36, but the gold
  page is HEARTS D p. 22, so it counts as a citation miss. a04 had the same
  problem in run 1. I have not widened the labels after seeing results, so
  citation accuracy slightly understates correctness.
- **Garbled PEN pages:** parts of WHO PEN 2020 use a font whose character codes
  are shifted. The ingester decodes lines that carry the shifted-space marker,
  but some text stays broken (for example "≥ 90" came out as "Ȳ 0"), so a few
  thresholds on those pages are unreliable as sources.
- **Section labels are heuristic:** the PDFs have no outline, so `section` comes
  from heading-like lines (joined across a line break since v2) and is
  sometimes a figure caption ("Fig. 3 Examples of foot ulcers").
- **PII scrubber gaps** (rule-based): a lowercase name that is not in the name
  list is missed ("my client otieno" is caught, "my client nyamweya" is not),
  as are numbers spelled out in words and partial dates such as "March 1985"
  without "born". It also over-redacts some capitalised two-word phrases
  ("Ask about Physical Activity" becomes "Ask about [NAME]").
- **Dosing filter gaps** (rule-based): a dose described without a number or
  amount word ("the usual amount") would pass. Removal works per claim, so a
  claim that mixes dosing with other advice is dropped whole.

## Limitations

- Four documents, in English only, from 2018–2020. Kenyan national guidelines
  and Kiswahili questions are not covered.
- Retrieval scores come from a small embedding model and the margin is thin:
  on the eval set the lowest answerable question scored 0.67 (0.70 before the
  heading fix), the highest off-topic one 0.646, and the gate is 0.66. A
  differently worded question could land on the wrong side.
- No clinician has reviewed the answers; the one manual review so far was a
  first pass by an AI assistant. Faithfulness comes from an LLM judge; a second
  model agrees on the score but not on which claims are partial, and the
  omission check that covers gaps has unmeasured precision (it over-flags).
- The eval set is small (40 questions) and written by the developer, so
  differences of one or two questions are noise.
- Referral routing was designed after seeing a23 fail, so the eval set does
  not test it independently. It needs new referral questions written by
  someone else.
- Routing makes referral answers longer and dearer (up to 11 passages,
  about $0.028 against $0.018), and triggers on any mention of "refer",
  including "refer to the table".
- The PDFs are CC BY-NC-SA, so this project and any deployment of it must be
  non-commercial.

## How to run

Requires Python 3.11+ and [uv](https://docs.astral.sh/uv/).

```bash
uv sync --extra embeddings --extra app        # install
cp .env.example .env                          # then edit; MOCK_LLM=1 needs no key
uv run python scripts/fetch_sources.py        # download the 4 WHO PDFs (checks SHA-256)
uv run python -m afya_guide_rag.build_index   # parse, chunk, embed (~2 min on CPU)
uv run streamlit run app/streamlit_app.py     # UI
uv run python evals/run_evals.py              # mock evals -> evals/results_mock.md (live: MOCK_LLM=0 -> evals/results.md)
uv run ruff check . && uv run pytest          # lint and 134 tests, offline
```

For live answers set `MOCK_LLM=0` and either export `ANTHROPIC_API_KEY` or run
`ant auth login`.

## Data sources and licences

All four documents are from WHO IRIS, accessed 2026-12-04, licensed
**CC BY-NC-SA 3.0 IGO**. Exact URLs, SHA-256 hashes and licence terms are in
[`data/raw/SOURCES.md`](data/raw/SOURCES.md).

| doc id | Document |
|---|---|
| `who-pen-2020` | WHO package of essential noncommunicable (PEN) disease interventions for primary health care (2020) |
| `hearts-d-2020` | HEARTS D: diagnosis and management of type 2 diabetes (2020) |
| `hearts-protocols-2018` | HEARTS technical package: evidence-based treatment protocols (2018) |
| `hearts-lifestyle-2018` | HEARTS technical package: healthy-lifestyle counselling (2018) |

The PDFs and the derived index are not committed. The demo
(`demo/replay.json`) contains short excerpts (up to 420 characters) of the
passages retrieved for six questions, with document and page, under the same
licence. No real patient, client or
beneficiary data is used anywhere: tests use fake identifiers and short
synthetic passages, and the eval questions are written for this project.
WHO does not endorse this project.

## Project layout

```
src/afya_guide_rag/  ingest, chunk, embed, retrieve, generate, llm, pii, safety, budget, cache, judge
app/                 Streamlit UI
data/raw/            SOURCES.md (PDFs are downloaded, not committed)
data/processed/      FAISS index + chunks (built locally, not committed)
evals/               questions, calibration set, runner, results, manual review
tests/               134 offline tests
scripts/             fetch_sources.py, record_demo.py, build_demo_page.py
demo/                recorded answers (replay.json) and the static demo page
```

## Licence

Code: MIT (see `LICENSE`). WHO documents: CC BY-NC-SA 3.0 IGO, see above.
