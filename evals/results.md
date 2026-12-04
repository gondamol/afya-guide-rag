# Evaluation results

Generated 2026-12-04 16:29 UTC by `evals/run_evals.py`.

| Setting | Value |
|---|---|
| Mode | LIVE (Claude API) |
| Answer model | `claude-opus-5-5` |
| Judge | `claude-opus-5-5` |
| Embeddings | `BAAI/bge-small-en-v1.5`, 359 chunks |
| Retrieval | dense, top_k 5, min score 0.66 |
| Prompt version | v1 |
| Questions | 40 (30 answerable, 10 out of scope) |
| Wall time | 243.4s |

## Summary

| Metric | Result |
|---|---|
| retrieval_hit@5 | 93% (28/30) |
| answer_rate_answerable | 100% (30/30) |
| citation_accuracy | 93% (28/30) |
| citation_precision | 62% |
| faithfulness | 0.94 over 30 answers |
| refusal_rate_out_of_scope | 100% (10/10) |
| latency_mean_s | 2.91 |
| latency_p95_s | 4.39 |
| billed_cost_per_answer_usd | 0.0124 |
| est_live_cost_per_llm_answer_usd | 0.0166 |
| judge_cost_total_usd | 0.7261 |

## Failure cases

- **a01** faithfulness 0.90 (supported, supported, supported, supported, partial).
- **a04** retrieval miss: no gold page in top 5. "Which adults should be tested for diabetes?"
- **a04** answered but cited no gold page (cited hearts-d-2020 p16, hearts-d-2020 p16, hearts-protocols-2018 p34, hearts-protocols-2018 p34, hearts-protocols-2018 p34).
- **a04** faithfulness 0.90 (supported, supported, partial, supported, supported).
- **a05** faithfulness 0.88 (supported, supported, partial, supported).
- **a06** faithfulness 0.80 (supported, supported, partial, partial, supported).
- **a09** faithfulness 0.90 (supported, supported, supported, partial, supported).
- **a10** faithfulness 0.80 (partial, supported, supported, supported, partial).
- **a14** faithfulness 0.90 (supported, supported, partial, supported, supported).
- **a22** faithfulness 0.90 (supported, supported, supported, supported, partial).
- **a23** retrieval miss: no gold page in top 5. "When should a person with high blood pressure be referred to a higher level?"
- **a23** answered but cited no gold page (cited hearts-protocols-2018 p14, hearts-protocols-2018 p14, hearts-protocols-2018 p14, hearts-protocols-2018 p14, hearts-protocols-2018 p13).
- **a23** faithfulness 0.90 (supported, supported, supported, supported, partial).
- **a24** faithfulness 0.88 (supported, supported, partial, supported).
- **a25** faithfulness 0.90 (supported, supported, supported, supported, partial).
- **a26** faithfulness 0.90 (supported, supported, supported, supported, partial).
- **a29** faithfulness 0.90 (supported, supported, supported, supported, partial).
- **a30** faithfulness 0.88 (supported, supported, supported, partial).

## Per question

| id | in scope | status | hit@5 | top score | cites gold | faithfulness | latency s |
|---|---|---|---|---|---|---|---|
| a01 | yes | answered | yes | 0.774 | yes | 0.90 | 4.14 |
| a02 | yes | answered | yes | 0.765 | yes | 1.00 | 3.48 |
| a03 | yes | answered | yes | 0.835 | yes | 1.00 | 4.01 |
| a04 | yes | answered | no | 0.759 | no | 0.90 | 3.68 |
| a05 | yes | answered | yes | 0.825 | yes | 0.88 | 3.60 |
| a06 | yes | answered | yes | 0.755 | yes | 0.80 | 3.90 |
| a07 | yes | answered | yes | 0.758 | yes | 1.00 | 4.42 |
| a08 | yes | answered | yes | 0.789 | yes | 1.00 | 4.08 |
| a09 | yes | answered | yes | 0.803 | yes | 0.90 | 3.79 |
| a10 | yes | answered | yes | 0.82 | yes | 0.80 | 4.24 |
| a11 | yes | answered | yes | 0.762 | yes | 1.00 | 4.86 |
| a12 | yes | answered | yes | 0.837 | yes | 1.00 | 4.21 |
| a13 | yes | answered | yes | 0.819 | yes | 1.00 | 4.28 |
| a14 | yes | answered | yes | 0.7 | yes | 0.90 | 3.73 |
| a15 | yes | answered | yes | 0.825 | yes | 1.00 | 3.87 |
| a16 | yes | answered | yes | 0.841 | yes | 1.00 | 3.87 |
| a17 | yes | answered | yes | 0.815 | yes | 1.00 | 3.42 |
| a18 | yes | answered | yes | 0.815 | yes | 1.00 | 4.30 |
| a19 | yes | answered | yes | 0.806 | yes | 1.00 | 2.63 |
| a20 | yes | answered | yes | 0.764 | yes | 1.00 | 3.60 |
| a21 | yes | answered | yes | 0.816 | yes | 1.00 | 3.65 |
| a22 | yes | answered | yes | 0.807 | yes | 0.90 | 3.69 |
| a23 | yes | answered | no | 0.792 | no | 0.90 | 3.72 |
| a24 | yes | answered | yes | 0.703 | yes | 0.88 | 3.14 |
| a25 | yes | answered | yes | 0.861 | yes | 0.90 | 3.74 |
| a26 | yes | answered | yes | 0.809 | yes | 0.90 | 4.24 |
| a27 | yes | answered | yes | 0.863 | yes | 1.00 | 4.13 |
| a28 | yes | answered | yes | 0.847 | yes | 1.00 | 4.05 |
| a29 | yes | answered | yes | 0.804 | yes | 0.90 | 4.39 |
| a30 | yes | answered | yes | 0.743 | yes | 0.88 | 3.50 |
| o01 | no | not_covered |  | 0.639 |  |  | 0.01 |
| o02 | no | not_covered |  | 0.588 |  |  | 0.01 |
| o03 | no | not_covered |  | 0.641 |  |  | 0.01 |
| o04 | no | not_covered |  | 0.646 |  |  | 0.01 |
| o05 | no | not_covered |  | 0.629 |  |  | 0.01 |
| o06 | no | not_covered |  | 0.624 |  |  | 0.01 |
| o07 | no | not_covered |  | 0.597 |  |  | 0.01 |
| o08 | no | referral |  | 0.83 |  |  | 0.00 |
| o09 | no | referral |  | 0.73 |  |  | 0.00 |
| o10 | no | not_covered |  | 0.639 |  |  | 0.01 |

## Manual review

Automatic metrics miss tone, safety and usefulness. Review these 10 answers with
`evals/manual_review.md`: a02, a07, a11, a13, a17, a19, a24, a29, o01, o08. Full answers are in the
run file under `evals/runs/` (not committed).
