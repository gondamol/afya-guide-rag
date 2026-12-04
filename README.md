# afya-guide-rag

[![CI](https://github.com/gondamol/afya-guide-rag/actions/workflows/ci.yml/badge.svg)](https://github.com/gondamol/afya-guide-rag/actions/workflows/ci.yml)

A question-answering assistant for community health workers on **hypertension
and type 2 diabetes**. It answers only from four public WHO guidance documents,
cites the document and page for every point, refuses when the guidance does not
cover a question, and never gives medicine doses.

**Status:** portfolio demonstration. It has not been tested with health
workers or reviewed by clinicians, and it is not a medical device. The
evaluation below was run in offline mock mode; see
[Evaluation](#evaluation) for what that does and does not measure.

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
    DOSE -- no --> RET[Retrieve top 5 chunks<br/>FAISS + bge-small]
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
   It scored lower on the eval set, so `dense` is the default.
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
[`evals/results.md`](evals/results.md). `evals/manual_review.md` is a
10-item checklist for a person to review 10 sampled answers.

### Latest results (mock mode)

| Metric | Result | Meaningful in mock mode? |
|---|---|---|
| Retrieval hit@5 | **93%** (28/30) | Yes: real embeddings and real index |
| Out-of-scope refusal | **100%** (10/10): 8 by the relevance gate, 2 by the dosing check | Yes for these two gates; the model's own refusal is not exercised |
| Answer rate on answerable questions | 90% (27/30) | No: the 3 refusals come from the mock's crude word matching |
| Citation accuracy (cites a gold page) | 78% (21/27) | Partly: the mock picks sentences by word overlap |
| Faithfulness | 1.00 | **No**: mock answers are copied sentences, so this is 1.0 by construction |
| Latency | 0.01 s mean | No: no model call |
| Cost per answer | $0 billed; about $0.011 estimated live | Rough: ~1,900 prompt tokens at $4/M; live output and thinking tokens add to it |

**Why mock numbers.** No API key was available on the build machine, so the
committed results come from `MOCK_LLM=1`, a deterministic extractive stand-in
that exercises every part of the pipeline except Claude itself. For live
answers and the LLM judge, run:

```bash
MOCK_LLM=0 uv run python evals/run_evals.py   # needs ANTHROPIC_API_KEY or `ant auth login`
```

Expected cost is roughly $1–2 for all 40 questions plus judging, and
`RUN_BUDGET_USD` (default $3) stops the run before it would go over.

**Decisions made from the evals**

- **Relevance threshold 0.66** was chosen on a separate 12-question calibration
  set (`evals/calibration.jsonl`, `evals/calibrate_threshold.py`), never on
  the eval questions: highest out-of-scope score plus 0.01. At the first guess
  of 0.55, a spot-check question about malaria treatment scored 0.657 and got
  through.
- **Dense over hybrid retrieval:** hit@5 was 93% dense and 90% hybrid.
- **Gold labels widened twice after the first run** (a22, a24): the retrieved
  pages gave the same advice in other words ("1 teaspoon of salt" rather than
  "5 g"). The change is commented in `build_questions.py`.

## Known failure cases

- **a23, "When should a person with high blood pressure be referred?"**: the
  referral list (HEARTS protocols pp. 38–39) never reaches the top 5. General
  BP pages outrank it.
- **a04, "Which adults should be tested for diabetes?"**: the right page
  (PEN p. 27) ranks 6th, just outside the top 5.
- **Garbled PEN pages:** parts of WHO PEN 2020 use a font whose character codes
  are shifted. The ingester decodes lines that carry the shifted-space marker,
  but some text stays broken (for example "≥ 90" came out as "Ȳ 0"), so a few
  thresholds on those pages are unreliable as sources.
- **Section labels are heuristic:** the PDFs have no outline, so `section` comes
  from heading-like lines and is sometimes a figure caption
  ("Fig. 3 Examples of").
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
  on the eval set the lowest answerable question scored 0.70, the highest
  off-topic one 0.646, and the gate is 0.66. A differently worded question
  could land on the wrong side.
- No clinician has reviewed the answers; the manual checklist is a template
  until someone does.
- The eval set is small (40 questions) and written by the developer, so
  differences of one or two questions are noise.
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
uv run python evals/run_evals.py              # evals -> evals/results.md
uv run ruff check . && uv run pytest          # lint and 121 tests, offline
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

The PDFs and the derived index are not committed. No real patient, client or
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
tests/               121 offline tests
scripts/             fetch_sources.py
```

## Licence

Code: MIT (see `LICENSE`). WHO documents: CC BY-NC-SA 3.0 IGO, see above.
