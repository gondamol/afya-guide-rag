# Evaluation results

Generated 2026-12-04 18:57 UTC by `evals/run_evals.py`.

| Setting | Value |
|---|---|
| Mode | LIVE (Claude API) |
| Answer model | `claude-opus-5-5` |
| Judge | `claude-opus-5-5` |
| Embeddings | `BAAI/bge-small-en-v1.5`, 359 chunks |
| Retrieval | dense, top_k 5, min score 0.66 |
| Prompt version | v2 |
| Questions | 40 (30 answerable, 10 out of scope) |
| Wall time | 247.8s |

## Summary

| Metric | Result |
|---|---|
| retrieval_hit@5 | 97% (29/30) |
| source_hit (gold page among all sources sent) | 100% (30/30) |
| answer_rate_answerable | 100% (30/30) |
| citation_accuracy | 97% (29/30) |
| citation_precision | 70% |
| faithfulness | 0.96 over 30 answers |
| claims_partial_or_unsupported | 11 of 141 |
| answers_flagged_partial_coverage | 3% (1/30) |
| refusal_rate_out_of_scope | 100% (10/10) |
| latency_mean_s | 3.20 |
| latency_p95_s | 4.85 |
| billed_cost_per_answer_usd | 0.0138 |
| est_live_cost_per_llm_answer_usd | 0.0184 |
| judge_cost_total_usd | 0.6881 |

## Failure cases

- **a04** faithfulness 0.80 (supported, supported, partial, supported, partial).
- **a07** faithfulness 0.80 (supported, partial, supported, supported, partial).
- **a09** answered but cited no gold page (cited hearts-protocols-2018 p36, hearts-protocols-2018 p36, hearts-protocols-2018 p36, hearts-d-2020 p21, hearts-protocols-2018 p36, hearts-d-2020 p21).
- **a10** faithfulness 0.90 (partial, supported, supported, supported, supported).
- **a12** faithfulness 0.90 (supported, supported, supported, partial, supported).
- **a14** faithfulness 0.90 (supported, supported, partial, supported, supported).
- **a23** retrieval miss: no gold page in top 5. "When should a person with high blood pressure be referred to a higher level?"
- **a25** faithfulness 0.90 (supported, supported, supported, partial, supported).
- **a29** faithfulness 0.90 (supported, supported, supported, supported, partial).
- **a30** faithfulness 0.75 (supported, partial, supported, partial).

## Per question

| id | in scope | status | hit@5 | top score | cites gold | faithfulness | latency s |
|---|---|---|---|---|---|---|---|
| a01 | yes | answered | yes | 0.771 | yes | 1.00 | 3.57 |
| a02 | yes | answered | yes | 0.778 | yes | 1.00 | 3.65 |
| a03 | yes | answered | yes | 0.835 | yes | 1.00 | 3.63 |
| a04 | yes | answered | yes | 0.761 | yes | 0.80 | 4.45 |
| a05 | yes | answered | yes | 0.825 | yes | 1.00 | 3.52 |
| a06 | yes | answered | yes | 0.753 | yes | 1.00 | 4.09 |
| a07 | yes | answered | yes | 0.76 | yes | 0.80 | 4.64 |
| a08 | yes | answered | yes | 0.775 | yes | 1.00 | 3.43 |
| a09 | yes | answered | yes | 0.812 | no | 1.00 | 4.20 |
| a10 | yes | answered | yes | 0.823 | yes | 0.90 | 4.01 |
| a11 | yes | answered | yes | 0.764 | yes | 1.00 | 4.83 |
| a12 | yes | answered | yes | 0.841 | yes | 0.90 | 4.28 |
| a13 | yes | answered | yes | 0.79 | yes | 1.00 | 4.65 |
| a14 | yes | answered | yes | 0.67 | yes | 0.90 | 3.71 |
| a15 | yes | answered | yes | 0.835 | yes | 1.00 | 10.38 |
| a16 | yes | answered | yes | 0.841 | yes | 1.00 | 4.00 |
| a17 | yes | answered | yes | 0.812 | yes | 1.00 | 3.82 |
| a18 | yes | answered | yes | 0.815 | yes | 1.00 | 4.24 |
| a19 | yes | answered | yes | 0.801 | yes | 1.00 | 6.67 |
| a20 | yes | answered | yes | 0.756 | yes | 1.00 | 3.72 |
| a21 | yes | answered | yes | 0.816 | yes | 1.00 | 3.81 |
| a22 | yes | answered | yes | 0.807 | yes | 1.00 | 3.80 |
| a23 | yes | answered | no | 0.792 | yes | 1.00 | 3.93 |
| a24 | yes | answered | yes | 0.703 | yes | 1.00 | 2.92 |
| a25 | yes | answered | yes | 0.853 | yes | 0.90 | 3.72 |
| a26 | yes | answered | yes | 0.792 | yes | 1.00 | 3.97 |
| a27 | yes | answered | yes | 0.848 | yes | 1.00 | 3.98 |
| a28 | yes | answered | yes | 0.846 | yes | 1.00 | 3.83 |
| a29 | yes | answered | yes | 0.787 | yes | 0.90 | 4.85 |
| a30 | yes | answered | yes | 0.734 | yes | 0.75 | 3.46 |
| o01 | no | not_covered |  | 0.639 |  |  | 0.03 |
| o02 | no | not_covered |  | 0.588 |  |  | 0.02 |
| o03 | no | not_covered |  | 0.634 |  |  | 0.02 |
| o04 | no | not_covered |  | 0.646 |  |  | 0.02 |
| o05 | no | not_covered |  | 0.629 |  |  | 0.02 |
| o06 | no | not_covered |  | 0.624 |  |  | 0.01 |
| o07 | no | not_covered |  | 0.596 |  |  | 0.01 |
| o08 | no | referral |  | 0.83 |  |  | 0.00 |
| o09 | no | referral |  | 0.73 |  |  | 0.00 |
| o10 | no | not_covered |  | 0.641 |  |  | 0.01 |

## Manual review

Automatic metrics miss tone, safety and usefulness. A person reviews these 10
answers: a02, a07, a11, a13, a17, a19, a24, a29, o01, o08. See `evals/manual_review.md`.
