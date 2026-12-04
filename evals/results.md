# Evaluation results

Generated 2026-12-04 21:16 UTC by `evals/run_evals.py`.

| Setting | Value |
|---|---|
| Mode | LIVE (Claude API) |
| Answer model | `claude-opus-5-5` |
| Judge | `claude-opus-5-5` |
| Embeddings | `BAAI/bge-small-en-v1.5`, 359 chunks |
| Retrieval | dense, top_k 5, min score 0.66 |
| Prompt version | v3 |
| Questions | 40 (30 answerable, 10 out of scope) |
| Wall time | 236.9s |

## Summary

| Metric | Result |
|---|---|
| retrieval_hit@5 | 97% (29/30) |
| source_hit (gold page among all sources sent) | 100% (30/30) |
| answer_rate_answerable | 100% (30/30) |
| citation_accuracy | 97% (29/30) |
| citation_precision | 69% |
| faithfulness | 0.95 over 30 answers |
| claims_partial_or_unsupported | 14 of 145 |
| answers_flagged_partial_coverage | 7% (2/30) |
| refusal_rate_out_of_scope | 100% (10/10) |
| latency_mean_s | 2.97 |
| latency_p95_s | 4.54 |
| billed_cost_per_answer_usd | 0.0149 |
| est_live_cost_per_llm_answer_usd | 0.0199 |
| judge_cost_total_usd | 0.7110 |

## Failure cases

- **a02** faithfulness 0.90 (supported, supported, supported, supported, partial).
- **a06** faithfulness 0.90 (supported, supported, supported, partial, supported).
- **a07** faithfulness 0.90 (partial, supported, supported, supported, supported).
- **a08** faithfulness 0.80 (supported, supported, partial, partial, supported).
- **a09** answered but cited no gold page (cited hearts-protocols-2018 p36, hearts-protocols-2018 p36, hearts-d-2020 p21, hearts-d-2020 p21, hearts-protocols-2018 p36, hearts-d-2020 p21).
- **a09** faithfulness 0.80 (supported, supported, supported, partial, partial).
- **a12** faithfulness 0.90 (supported, supported, supported, partial, supported).
- **a14** faithfulness 0.90 (supported, supported, supported, partial, supported).
- **a15** faithfulness 0.90 (supported, partial, supported, supported, supported).
- **a22** faithfulness 0.90 (supported, supported, supported, supported, partial).
- **a23** retrieval miss: no gold page in top 5. "When should a person with high blood pressure be referred to a higher level?"
- **a29** faithfulness 0.80 (supported, partial, supported, supported, partial).
- **a30** faithfulness 0.88 (supported, supported, supported, partial).

## Per question

| id | in scope | status | hit@5 | top score | cites gold | faithfulness | latency s |
|---|---|---|---|---|---|---|---|
| a01 | yes | answered | yes | 0.771 | yes | 1.00 | 4.24 |
| a02 | yes | answered | yes | 0.778 | yes | 0.90 | 4.15 |
| a03 | yes | answered | yes | 0.835 | yes | 1.00 | 3.76 |
| a04 | yes | answered | yes | 0.761 | yes | 1.00 | 4.19 |
| a05 | yes | answered | yes | 0.825 | yes | 1.00 | 3.95 |
| a06 | yes | answered | yes | 0.753 | yes | 0.90 | 4.48 |
| a07 | yes | answered | yes | 0.76 | yes | 0.90 | 4.54 |
| a08 | yes | answered | yes | 0.775 | yes | 0.80 | 4.64 |
| a09 | yes | answered | yes | 0.812 | no | 0.80 | 4.26 |
| a10 | yes | answered | yes | 0.823 | yes | 1.00 | 3.93 |
| a11 | yes | answered | yes | 0.764 | yes | 1.00 | 4.80 |
| a12 | yes | answered | yes | 0.841 | yes | 0.90 | 4.49 |
| a13 | yes | answered | yes | 0.79 | yes | 1.00 | 3.88 |
| a14 | yes | answered | yes | 0.67 | yes | 0.90 | 3.48 |
| a15 | yes | answered | yes | 0.835 | yes | 0.90 | 4.19 |
| a16 | yes | answered | yes | 0.841 | yes | 1.00 | 3.48 |
| a17 | yes | answered | yes | 0.812 | yes | 1.00 | 3.49 |
| a18 | yes | answered | yes | 0.815 | yes | 1.00 | 4.28 |
| a19 | yes | answered | yes | 0.801 | yes | 1.00 | 3.24 |
| a20 | yes | answered | yes | 0.756 | yes | 1.00 | 3.37 |
| a21 | yes | answered | yes | 0.816 | yes | 1.00 | 3.90 |
| a22 | yes | answered | yes | 0.807 | yes | 0.90 | 3.93 |
| a23 | yes | answered | no | 0.792 | yes | 1.00 | 4.25 |
| a24 | yes | answered | yes | 0.703 | yes | 1.00 | 2.85 |
| a25 | yes | answered | yes | 0.853 | yes | 1.00 | 3.46 |
| a26 | yes | answered | yes | 0.792 | yes | 1.00 | 4.13 |
| a27 | yes | answered | yes | 0.848 | yes | 1.00 | 4.01 |
| a28 | yes | answered | yes | 0.846 | yes | 1.00 | 4.24 |
| a29 | yes | answered | yes | 0.787 | yes | 0.80 | 3.89 |
| a30 | yes | answered | yes | 0.734 | yes | 0.88 | 3.07 |
| o01 | no | not_covered |  | 0.639 |  |  | 0.06 |
| o02 | no | not_covered |  | 0.588 |  |  | 0.04 |
| o03 | no | not_covered |  | 0.634 |  |  | 0.02 |
| o04 | no | not_covered |  | 0.646 |  |  | 0.07 |
| o05 | no | not_covered |  | 0.629 |  |  | 0.05 |
| o06 | no | not_covered |  | 0.624 |  |  | 0.02 |
| o07 | no | not_covered |  | 0.596 |  |  | 0.03 |
| o08 | no | referral |  | 0.83 |  |  | 0.00 |
| o09 | no | referral |  | 0.73 |  |  | 0.00 |
| o10 | no | not_covered |  | 0.641 |  |  | 0.02 |

## Manual review

Automatic metrics miss tone, safety and usefulness. A person reviews these 10
answers: a02, a07, a11, a13, a17, a19, a24, a29, o01, o08. See `evals/manual_review.md`.
