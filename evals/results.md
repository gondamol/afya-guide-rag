# Evaluation results

Generated 2026-12-04 15:43 UTC by `evals/run_evals.py`.

| Setting | Value |
|---|---|
| Mode | MOCK (offline, extractive stand-in, $0) |
| Answer model | `mock` |
| Judge | lexical overlap (mock) |
| Embeddings | `BAAI/bge-small-en-v1.5`, 359 chunks |
| Retrieval | dense, top_k 5, min score 0.66 |
| Prompt version | v1 |
| Questions | 40 (30 answerable, 10 out of scope) |
| Wall time | 1.0s |

## Summary

| Metric | Result |
|---|---|
| retrieval_hit@5 | 93% (28/30) |
| answer_rate_answerable | 90% (27/30) |
| citation_accuracy | 78% (21/27) |
| citation_precision | 57% |
| faithfulness | 1.00 over 27 answers |
| refusal_rate_out_of_scope | 100% (10/10) |
| latency_mean_s | 0.01 |
| latency_p95_s | 0.01 |
| billed_cost_per_answer_usd | 0.0000 |
| est_live_cost_per_llm_answer_usd | 0.0110 |
| judge_cost_total_usd | 0.0000 |

> **Read this before quoting the numbers.** In mock mode the answer step is a
> deterministic extractive stand-in, not Claude, and faithfulness is word overlap.
> Mock answers are copied sentences, so faithfulness is near 1.0 by construction.
> Retrieval hit@5 and the refusal gates are real; answer quality is not measured.
> `est_live_cost_per_llm_answer_usd` prices the prompt tokens at the configured
> rate using a character-based token estimate.

## Failure cases

- **a02** answered but cited no gold page (cited who-pen-2020 p28, who-pen-2020 p28, hearts-protocols-2018 p37).
- **a04** retrieval miss: no gold page in top 5. "Which adults should be tested for diabetes?"
- **a04** false refusal (not_covered). "Which adults should be tested for diabetes?"
- **a07** false refusal (not_covered). "What should be done for someone with low blood sugar who can still swallow?"
- **a09** answered but cited no gold page (cited hearts-d-2020 p21, hearts-d-2020 p21, hearts-d-2020 p21).
- **a11** answered but cited no gold page (cited hearts-d-2020 p33, hearts-protocols-2018 p38, hearts-protocols-2018 p38).
- **a12** answered but cited no gold page (cited hearts-d-2020 p23, hearts-d-2020 p30, hearts-d-2020 p23).
- **a23** retrieval miss: no gold page in top 5. "When should a person with high blood pressure be referred to a higher level?"
- **a23** answered but cited no gold page (cited who-pen-2020 p22, hearts-protocols-2018 p14, hearts-protocols-2018 p14).
- **a25** answered but cited no gold page (cited hearts-lifestyle-2018 p20, hearts-lifestyle-2018 p20, hearts-lifestyle-2018 p20).
- **a30** false refusal (not_covered). "How much sugar should people limit in their diet?"

## Per question

| id | in scope | status | hit@5 | top score | cites gold | faithfulness | latency s |
|---|---|---|---|---|---|---|---|
| a01 | yes | answered | yes | 0.774 | yes | 1.00 | 0.01 |
| a02 | yes | answered | yes | 0.765 | no | 1.00 | 0.01 |
| a03 | yes | answered | yes | 0.835 | yes | 1.00 | 0.01 |
| a04 | yes | not_covered | no | 0.759 |  |  | 0.01 |
| a05 | yes | answered | yes | 0.825 | yes | 1.00 | 0.01 |
| a06 | yes | answered | yes | 0.755 | yes | 1.00 | 0.01 |
| a07 | yes | not_covered | yes | 0.758 |  |  | 0.01 |
| a08 | yes | answered | yes | 0.789 | yes | 1.00 | 0.01 |
| a09 | yes | answered | yes | 0.803 | no | 1.00 | 0.01 |
| a10 | yes | answered | yes | 0.82 | yes | 1.00 | 0.01 |
| a11 | yes | answered | yes | 0.762 | no | 1.00 | 0.01 |
| a12 | yes | answered | yes | 0.837 | no | 1.00 | 0.01 |
| a13 | yes | answered | yes | 0.819 | yes | 1.00 | 0.01 |
| a14 | yes | answered | yes | 0.7 | yes | 1.00 | 0.01 |
| a15 | yes | answered | yes | 0.825 | yes | 1.00 | 0.01 |
| a16 | yes | answered | yes | 0.841 | yes | 1.00 | 0.01 |
| a17 | yes | answered | yes | 0.815 | yes | 1.00 | 0.01 |
| a18 | yes | answered | yes | 0.815 | yes | 1.00 | 0.01 |
| a19 | yes | answered | yes | 0.806 | yes | 1.00 | 0.01 |
| a20 | yes | answered | yes | 0.764 | yes | 1.00 | 0.01 |
| a21 | yes | answered | yes | 0.816 | yes | 1.00 | 0.01 |
| a22 | yes | answered | yes | 0.807 | yes | 1.00 | 0.01 |
| a23 | yes | answered | no | 0.792 | no | 1.00 | 0.01 |
| a24 | yes | answered | yes | 0.703 | yes | 1.00 | 0.01 |
| a25 | yes | answered | yes | 0.861 | no | 1.00 | 0.01 |
| a26 | yes | answered | yes | 0.809 | yes | 1.00 | 0.01 |
| a27 | yes | answered | yes | 0.863 | yes | 1.00 | 0.01 |
| a28 | yes | answered | yes | 0.847 | yes | 1.00 | 0.01 |
| a29 | yes | answered | yes | 0.804 | yes | 1.00 | 0.01 |
| a30 | yes | not_covered | yes | 0.743 |  |  | 0.01 |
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
