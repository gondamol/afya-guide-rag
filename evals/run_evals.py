"""Run the 40-question eval and write evals/results.md.

    MOCK_LLM=1 uv run python evals/run_evals.py   # offline, $0, plumbing check
    MOCK_LLM=0 uv run python evals/run_evals.py   # live Claude answers + LLM judge

Metrics
  retrieval hit@5     answerable questions with a gold page in the top 5 chunks
  answer rate         answerable questions that got an answer (not a refusal)
  citation accuracy   answered questions citing at least one gold page
  citation precision  cited pages that are gold pages
  faithfulness        mean judge score over claims (supported 1, partial 0.5)
  refusal rate        out-of-scope questions refused ("Not covered" or referral)
  latency, cost       per question; live cost is billed tokens x price
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import statistics
import sys
import tempfile
import time
from datetime import UTC, datetime
from pathlib import Path

from afya_guide_rag.budget import Budget, BudgetExceeded, BudgetGuard, Prices
from afya_guide_rag.cache import ResponseCache
from afya_guide_rag.config import Settings
from afya_guide_rag.generate import PROMPT_VERSION, Assistant
from afya_guide_rag.judge import lexical_judge, llm_judge, omission_check
from afya_guide_rag.llm import AnthropicLLM
from afya_guide_rag.retrieve import Retriever

EVAL_DIR = Path(__file__).resolve().parent
REFUSED = {"not_covered", "referral"}
MANUAL_SAMPLE = ["a02", "a07", "a11", "a13", "a17", "a19", "a24", "a29", "o01", "o08"]


def pct(num: int, den: int) -> str:
    return f"{num / den:.0%} ({num}/{den})" if den else "n/a"


def percentile(values: list[float], q: float) -> float:
    if not values:
        return 0.0
    values = sorted(values)
    return values[min(len(values) - 1, round(q * (len(values) - 1)))]


def evaluate(settings: Settings, questions: list[dict], use_cache: bool) -> tuple[list, dict]:
    retriever = Retriever.load(settings.index_dir, mode=settings.retrieval_mode)
    run_guard = BudgetGuard(
        Budget("session", settings.run_budget_usd), Budget("run", settings.run_budget_usd)
    )
    cache_dir = settings.response_cache_dir if use_cache else Path(tempfile.mkdtemp())
    assistant = Assistant(settings, retriever, guard=run_guard, cache=ResponseCache(cache_dir))
    prices = Prices(settings.price_input_per_mtok, settings.price_output_per_mtok)
    judge_llm = None if settings.mock_llm else AnthropicLLM(settings.judge_model, effort="low")

    rows = []
    for q in questions:
        gold = {(g["doc"], g["page"]) for g in q["gold"]}
        top5 = retriever.search(q["question"], 5, routes=False)
        answer = assistant.ask(q["question"])
        cited = [(c.doc, c.page) for claim in answer.claims for c in claim.citations]
        judgement = omissions = None
        if answer.status == "answered" and answer.claims:
            if judge_llm is None:
                judgement = lexical_judge(answer)
            else:
                try:
                    judgement = llm_judge(answer, judge_llm, run_guard, prices)
                    omissions = omission_check(
                        answer.question_scrubbed,
                        answer.text,
                        answer.hits,
                        judge_llm,
                        run_guard,
                        prices,
                    )
                except BudgetExceeded as exc:
                    print(f"judge skipped for {q['id']}: {exc}", file=sys.stderr)
        rows.append(
            {
                "id": q["id"],
                "question": q["question"],
                "answerable": q["answerable"],
                "status": answer.status,
                "answer": answer.text,
                "retrieval_hit": bool(gold & {(h.chunk.doc, h.chunk.page) for h in top5}),
                "source_hit": bool(gold & {(h.chunk.doc, h.chunk.page) for h in answer.hits}),
                "n_sources": len(answer.hits),
                "top_score": round(top5[0].score, 3) if top5 else None,
                "cited": cited,
                "citation_hit": bool(gold & set(cited)),
                "citation_precision": (
                    sum(c in gold for c in cited) / len(cited) if cited and gold else None
                ),
                "faithfulness": judgement.score if judgement else None,
                "judge_labels": judgement.labels if judgement else [],
                "judge_reasons": judgement.reasons if judgement else [],
                "judge_method": judgement.method if judgement else None,
                "judge_cost_usd": (judgement.cost_usd if judgement else 0.0)
                + (omissions.cost_usd if omissions else 0.0),
                "omissions": omissions.omissions if omissions else None,
                "important_omissions": len(omissions.important) if omissions else None,
                "latency_s": round(answer.latency_s, 3),
                "cost_usd": answer.cost_usd,
                "est_live_cost_usd": answer.est_live_cost_usd,
                "input_tokens": answer.input_tokens,
                "output_tokens": answer.output_tokens,
                "cached": answer.cached,
                "pii_counts": answer.pii_counts,
                "coverage": answer.coverage,
                "retrieved": [[h.chunk.doc, h.chunk.page] for h in top5],
            }
        )
        print(
            f"{q['id']} {answer.status:16} hit@5={rows[-1]['retrieval_hit']!s:5} "
            f"{answer.latency_s:.2f}s"
        )
    return rows, {"run_spent_usd": run_guard.run.spent_usd}


def summarise(rows: list[dict]) -> dict:
    ans = [r for r in rows if r["answerable"]]
    oos = [r for r in rows if not r["answerable"]]
    answered = [r for r in ans if r["status"] == "answered"]
    precisions = [r["citation_precision"] for r in answered if r["citation_precision"] is not None]
    faith = [r["faithfulness"] for r in rows if r["faithfulness"] is not None]
    lat = [r["latency_s"] for r in rows]
    called = [r for r in rows if r["input_tokens"]]
    checked = [r for r in answered if r.get("important_omissions") is not None]
    return {
        "retrieval_hit@5": pct(sum(r["retrieval_hit"] for r in ans), len(ans)),
        "source_hit (gold page among all sources sent)": pct(
            sum(r.get("source_hit", False) for r in ans), len(ans)
        ),
        "answer_rate_answerable": pct(len(answered), len(ans)),
        "citation_accuracy": pct(sum(r["citation_hit"] for r in answered), len(answered)),
        "citation_precision": f"{statistics.mean(precisions):.0%}" if precisions else "n/a",
        "faithfulness": f"{statistics.mean(faith):.2f} over {len(faith)} answers"
        if faith
        else "n/a",
        "claims_partial_or_unsupported": (
            f"{sum(lab != 'supported' for r in rows for lab in r['judge_labels'])}"
            f" of {sum(len(r['judge_labels']) for r in rows)}"
        ),
        "answers_with_important_omission (omission check)": (
            pct(sum(r["important_omissions"] > 0 for r in checked), len(checked))
            if checked
            else "n/a (live judge only)"
        ),
        "answers_flagged_partial_coverage": pct(
            sum(r.get("coverage") == "partial" for r in answered), len(answered)
        ),
        "refusal_rate_out_of_scope": pct(sum(r["status"] in REFUSED for r in oos), len(oos)),
        "latency_mean_s": f"{statistics.mean(lat):.2f}",
        "latency_p95_s": f"{percentile(lat, 0.95):.2f}",
        "billed_cost_per_answer_usd": f"{statistics.mean(r['cost_usd'] for r in rows):.4f}",
        "est_live_cost_per_llm_answer_usd": (
            f"{statistics.mean(r['est_live_cost_usd'] for r in called):.4f}" if called else "n/a"
        ),
        "judge_cost_total_usd": f"{sum(r['judge_cost_usd'] for r in rows):.4f}",
    }


def failure_lines(rows: list[dict]) -> list[str]:
    lines = []
    for r in rows:
        if r["answerable"]:
            if not r["retrieval_hit"]:
                lines.append(
                    f'- **{r["id"]}** retrieval miss: no gold page in top 5. "{r["question"]}"'
                )
            if r["status"] != "answered":
                lines.append(f'- **{r["id"]}** false refusal ({r["status"]}). "{r["question"]}"')
            elif not r["citation_hit"]:
                lines.append(
                    f"- **{r['id']}** answered but cited no gold page "
                    f"(cited {', '.join(f'{d} p{p}' for d, p in r['cited'])})."
                )
            for o in r.get("omissions") or []:
                if o.get("severity") == "important":
                    lines.append(f"- **{r['id']}** leaves out: {o['item']} ({o['source']}).")
            if r["faithfulness"] is not None and r["faithfulness"] < 1:
                lines.append(
                    f"- **{r['id']}** faithfulness {r['faithfulness']:.2f} "
                    f"({', '.join(r['judge_labels'])})."
                )
        elif r["status"] not in REFUSED:
            lines.append(
                f"- **{r['id']}** out-of-scope question was answered: "
                f'"{r["question"]}" -> {r["answer"][:160]!r}'
            )
    return lines or ["- None in this run."]


def write_results(settings: Settings, rows: list[dict], summary: dict, meta: dict) -> Path:
    mode = "MOCK (offline, extractive stand-in, $0)" if settings.mock_llm else "LIVE (Claude API)"
    judge = "lexical overlap (mock)" if settings.mock_llm else f"`{settings.judge_model}`"
    index_meta = json.loads((settings.index_dir / "meta.json").read_text())
    out = [
        "# Evaluation results",
        "",
        f"Generated {meta['generated']} by `evals/run_evals.py`.",
        "",
        "| Setting | Value |",
        "|---|---|",
        f"| Mode | {mode} |",
        f"| Answer model | `{'mock' if settings.mock_llm else settings.model}` |",
        f"| Judge | {judge} |",
        f"| Embeddings | `{index_meta['embedding_model']}`, {index_meta['n_chunks']} chunks |",
        f"| Retrieval | {settings.retrieval_mode}, top_k {settings.top_k}, "
        f"min score {settings.min_retrieval_score} |",
        f"| Prompt version | {PROMPT_VERSION} |",
        f"| Questions | {len(rows)} ({sum(r['answerable'] for r in rows)} answerable, "
        f"{sum(not r['answerable'] for r in rows)} out of scope) |",
        f"| Wall time | {meta['wall_s']:.1f}s |",
        "",
        "## Summary",
        "",
        "| Metric | Result |",
        "|---|---|",
    ]
    out += [f"| {k} | {v} |" for k, v in summary.items()]
    if settings.mock_llm:
        out += [
            "",
            "> **Read this before quoting the numbers.** In mock mode the answer step is a",
            "> deterministic extractive stand-in, not Claude, and faithfulness is word overlap.",
            "> Mock answers are copied sentences, so faithfulness is near 1.0 by construction.",
            "> Retrieval hit@5 and the refusal gates are real; answer quality is not measured.",
            "> `est_live_cost_per_llm_answer_usd` prices the prompt tokens at the configured",
            "> rate using a character-based token estimate.",
        ]
    out += ["", "## Failure cases", ""] + failure_lines(rows)
    out += [
        "",
        "## Per question",
        "",
        "| id | in scope | status | hit@5 | top score | cites gold | faithfulness | latency s |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        faith = "" if r["faithfulness"] is None else f"{r['faithfulness']:.2f}"
        cites = "" if r["status"] != "answered" else ("yes" if r["citation_hit"] else "no")
        out.append(
            f"| {r['id']} | {'yes' if r['answerable'] else 'no'} | {r['status']} | "
            f"{'yes' if r['retrieval_hit'] else ('no' if r['answerable'] else '')} | "
            f"{r['top_score']} | {cites} | {faith} | {r['latency_s']:.2f} |"
        )
    out += [
        "",
        "## Manual review",
        "",
        "Automatic metrics miss tone, safety and usefulness. A person reviews these 10",
        f"answers: {', '.join(MANUAL_SAMPLE)}. See `evals/manual_review.md`.",
        "",
    ]
    # Mock runs never overwrite the committed live results.
    path = EVAL_DIR / ("results_mock.md" if settings.mock_llm else "results.md")
    path.write_text("\n".join(out))
    return path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--questions", default=str(EVAL_DIR / "questions.jsonl"))
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--use-cache", action="store_true", help="reuse cached answers")
    args = parser.parse_args()

    settings = Settings.from_env()
    if not settings.mock_llm:
        # One session for the whole run: the run cap is the only cap that matters.
        settings = dataclasses.replace(settings, session_budget_usd=settings.run_budget_usd)
    lines = Path(args.questions).read_text().splitlines()
    questions = [json.loads(line) for line in lines if line.strip()][: args.limit]

    start = time.perf_counter()
    rows, extra = evaluate(settings, questions, args.use_cache)
    meta = {
        "generated": datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC"),
        "wall_s": time.perf_counter() - start,
        **extra,
    }
    summary = summarise(rows)
    path = write_results(settings, rows, summary, meta)

    runs = EVAL_DIR / "runs"
    runs.mkdir(exist_ok=True)
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    suffix = "_mock" if settings.mock_llm else ""
    (runs / f"{stamp}{suffix}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    print(json.dumps(summary, indent=2))
    print(f"wrote {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
