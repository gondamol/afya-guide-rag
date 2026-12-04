# Evaluation results

Generated 2026-12-04 21:43 UTC by `evals/run_evals.py --use-cache`: the same v3 answers as `results_judge_sonnet.md`, re-judged by Opus with the omission check. Latency and answer cost are zero here because the answers came from the cache.

| Setting | Value |
|---|---|
| Mode | LIVE (Claude API) |
| Answer model | `claude-opus-5-5` |
| Judge | `claude-opus-5-5` |
| Embeddings | `BAAI/bge-small-en-v1.5`, 359 chunks |
| Retrieval | dense, top_k 5, min score 0.66 |
| Prompt version | v3 |
| Questions | 40 (30 answerable, 10 out of scope) |
| Wall time | 231.5s |

## Summary

| Metric | Result |
|---|---|
| retrieval_hit@5 | 97% (29/30) |
| source_hit (gold page among all sources sent) | 100% (30/30) |
| answer_rate_answerable | 100% (30/30) |
| citation_accuracy | 97% (29/30) |
| citation_precision | 68% |
| faithfulness | 0.95 over 30 answers |
| claims_partial_or_unsupported | 13 of 145 |
| answers_with_important_omission (omission check) | 40% (12/30) |
| answers_flagged_partial_coverage | 7% (2/30) |
| refusal_rate_out_of_scope | 100% (10/10) |
| latency_mean_s | 0.02 |
| latency_p95_s | 0.04 |
| billed_cost_per_answer_usd | 0.0000 |
| est_live_cost_per_llm_answer_usd | n/a |
| judge_cost_total_usd | 1.2322 |

## Failure cases

- **a01** leaves out: The answer lists signs of acute metabolic deterioration but does not say to refer urgently when they are present. (hearts-d-2020 p.26; hearts-d-2020 p.12).
- **a02** faithfulness 0.90 (supported, supported, supported, supported, partial).
- **a04** leaves out: For some populations (e.g., South Asian), the overweight threshold is lower: risks seen at BMI 25 in Caucasians occur at BMI about 23. (hearts-protocols-2018 p.34).
- **a04** leaves out: Signs of acute deterioration (severe dehydration, deep rapid Kussmaul breathing, altered consciousness) and complications (heart disease, stroke, kidney disease, vision loss, diabetic foot) should prompt testing and assessment. (who-pen-2020 p.27).
- **a04** faithfulness 0.90 (supported, supported, supported, supported, partial).
- **a06** faithfulness 0.90 (supported, supported, supported, partial, supported).
- **a07** faithfulness 0.90 (supported, partial, supported, supported, supported).
- **a09** answered but cited no gold page (cited hearts-protocols-2018 p36, hearts-protocols-2018 p36, hearts-d-2020 p21, hearts-d-2020 p21, hearts-d-2020 p21, hearts-protocols-2018 p36).
- **a09** leaves out: Patients with eGFR <60 combined with albuminuria should be referred for specialist assessment. (hearts-d-2020 p.22).
- **a09** faithfulness 0.90 (supported, supported, supported, supported, partial).
- **a10** leaves out: Foot-related signs of neuropathy: inability to feel heat or cold, change in foot shape, dry cracked skin, blisters, sores, ulcers, infected corns or ingrown toenails; absence of symptoms does not exclude foot problems (hearts-d-2020 p.31).
- **a10** faithfulness 0.90 (partial, supported, supported, supported, supported).
- **a11** leaves out: Any severe infection (not only foot ulcer) is an urgent referral criterion (hearts-protocols-2018 p.38).
- **a11** leaves out: Foot problems needing urgent referral also include spreading infection, suspected acute Charcot arthropathy, and unexplained red swollen foot (hearts-d-2020 p.33).
- **a11** faithfulness 0.90 (supported, supported, supported, partial, supported).
- **a12** faithfulness 0.90 (supported, supported, partial, supported, supported).
- **a13** leaves out: Refer (non-urgently) patients with a foot ulcer when trained management isn't available at primary level, and those with gross foot deformities, absent foot pulses, or suspected limb ischaemia. (hearts-d-2020 p.34).
- **a14** faithfulness 0.90 (supported, supported, supported, partial, supported).
- **a15** leaves out: Target for adequate control: HbA1c <7% (may be relaxed to <8% in people with frequent severe hypoglycaemia, severe complications or low life expectancy); fasting plasma glucose target ≤7.0 mmol/l (126 mg/dl) (hearts-protocols-2018 p.35; who-pen-2020 p.33).
- **a16** leaves out: If HbA1c is not available, fasting plasma glucose ≤7.0 mmol/L (126 mg/dL), with postprandial glucose ≤9.0 mmol/L (160 mg/dL) if available, can be used to judge control instead. (who-pen-2020 p.33; hearts-d-2020 p.17, p.27).
- **a18** leaves out: Patients with SBP ≥160 mmHg or DBP ≥100 mmHg may need immediate treatment based on one assessment, so they should not simply wait for a second visit. (hearts-protocols-2018 p.13).
- **a18** leaves out: Every patient with an elevated blood pressure reading needs immediate follow-up. (hearts-protocols-2018 p.12).
- **a22** leaves out: Teach the client how to take the medicines at home: show the correct dose, and explain how many times a day and at what time to take them (ideally once daily at the same time each day). (hearts-protocols-2018 p.14).
- **a22** leaves out: Check the client's understanding of how to take the medicines before they leave. (hearts-protocols-2018 p.14).
- **a22** leaves out: If the client feels faint on standing, check blood pressure while standing. A systolic consistently below 110 mmHg on treatment means the dose or number of medicines may need to be reduced. (hearts-protocols-2018 p.14).
- **a23** retrieval miss: no gold page in top 5. "When should a person with high blood pressure be referred to a higher level?"
- **a23** leaves out: Refer if serious adverse events from treatment or a major medical event intervenes (specialist referral needed) (hearts-protocols-2018 p.14).
- **a23** faithfulness 0.90 (supported, partial, supported, supported, supported).
- **a24** faithfulness 0.83 (partial, supported, supported).
- **a27** faithfulness 0.90 (supported, supported, supported, supported, partial).
- **a29** leaves out: When the person screens positive (e.g., yes to the alcohol-risk question), give brief advice and refer for further counselling and tests (e.g., AUDIT), with the score deciding next steps. (hearts-lifestyle-2018 p.24).
- **a30** faithfulness 0.88 (supported, supported, supported, partial).

## Per question

| id | in scope | status | hit@5 | top score | cites gold | faithfulness | latency s |
|---|---|---|---|---|---|---|---|
| a01 | yes | answered | yes | 0.771 | yes | 1.00 | 0.01 |
| a02 | yes | answered | yes | 0.778 | yes | 0.90 | 0.01 |
| a03 | yes | answered | yes | 0.835 | yes | 1.00 | 0.03 |
| a04 | yes | answered | yes | 0.761 | yes | 0.90 | 0.02 |
| a05 | yes | answered | yes | 0.825 | yes | 1.00 | 0.04 |
| a06 | yes | answered | yes | 0.753 | yes | 0.90 | 0.01 |
| a07 | yes | answered | yes | 0.76 | yes | 0.90 | 0.01 |
| a08 | yes | answered | yes | 0.775 | yes | 1.00 | 0.01 |
| a09 | yes | answered | yes | 0.812 | no | 0.90 | 0.01 |
| a10 | yes | answered | yes | 0.823 | yes | 0.90 | 0.01 |
| a11 | yes | answered | yes | 0.764 | yes | 0.90 | 0.03 |
| a12 | yes | answered | yes | 0.841 | yes | 0.90 | 0.04 |
| a13 | yes | answered | yes | 0.79 | yes | 1.00 | 0.03 |
| a14 | yes | answered | yes | 0.67 | yes | 0.90 | 0.03 |
| a15 | yes | answered | yes | 0.835 | yes | 1.00 | 0.01 |
| a16 | yes | answered | yes | 0.841 | yes | 1.00 | 0.01 |
| a17 | yes | answered | yes | 0.812 | yes | 1.00 | 0.01 |
| a18 | yes | answered | yes | 0.815 | yes | 1.00 | 0.01 |
| a19 | yes | answered | yes | 0.801 | yes | 1.00 | 0.03 |
| a20 | yes | answered | yes | 0.756 | yes | 1.00 | 0.05 |
| a21 | yes | answered | yes | 0.816 | yes | 1.00 | 0.03 |
| a22 | yes | answered | yes | 0.807 | yes | 1.00 | 0.04 |
| a23 | yes | answered | no | 0.792 | yes | 0.90 | 0.06 |
| a24 | yes | answered | yes | 0.703 | yes | 0.83 | 0.01 |
| a25 | yes | answered | yes | 0.853 | yes | 1.00 | 0.01 |
| a26 | yes | answered | yes | 0.792 | yes | 1.00 | 0.01 |
| a27 | yes | answered | yes | 0.848 | yes | 0.90 | 0.01 |
| a28 | yes | answered | yes | 0.846 | yes | 1.00 | 0.01 |
| a29 | yes | answered | yes | 0.787 | yes | 1.00 | 0.01 |
| a30 | yes | answered | yes | 0.734 | yes | 0.88 | 0.01 |
| o01 | no | not_covered |  | 0.639 |  |  | 0.01 |
| o02 | no | not_covered |  | 0.588 |  |  | 0.01 |
| o03 | no | not_covered |  | 0.634 |  |  | 0.01 |
| o04 | no | not_covered |  | 0.646 |  |  | 0.01 |
| o05 | no | not_covered |  | 0.629 |  |  | 0.01 |
| o06 | no | not_covered |  | 0.624 |  |  | 0.01 |
| o07 | no | not_covered |  | 0.596 |  |  | 0.01 |
| o08 | no | referral |  | 0.83 |  |  | 0.00 |
| o09 | no | referral |  | 0.73 |  |  | 0.00 |
| o10 | no | not_covered |  | 0.641 |  |  | 0.01 |

## Manual review

Automatic metrics miss tone, safety and usefulness. A person reviews these 10
answers: a02, a07, a11, a13, a17, a19, a24, a29, o01, o08. See `evals/manual_review.md`.
