# Model card — CyberShield AI

## Overview

- **Selected baseline:** XGBoost binary classifier, supervised normal-vs-attack flow classification.
- **Training:** 75,608 development flows (unique nonconflicting training vectors), seed 42.
- **Validation:** 25,203 flows, with highest validation recall subject to FPR ≤5%; average precision breaks ties.
- **Selected configuration:** 120 trees, maximum depth 7, learning rate 0.12, subsample and column sample 0.85; frozen threshold 0.6229332089424133.
- **Inputs:** 42 raw features; seven derived features; 77 encoded columns. ID, attack category, and label excluded.
- **Output:** score and binary alert; score not established as a calibrated probability.
- **Intended use:** offline research and future human-reviewed triage after independent evaluation.
- **Excluded use:** automated blocking, production performance guarantees, individual attribution, or use on unauthorized network traffic.

## Evaluation

| Metric | Official test | Target |
|---|---:|---:|
| Accuracy | 90.12% | ≥90% |
| Precision | 86.51% | ≥90% |
| Recall | 97.21% | ≥95% |
| F1 | 91.55% | ≥90% |
| ROC-AUC | 0.9846 | ≥0.95 |
| FPR | 18.57% | ≤5% |

Official test: 82,332 flows; true negatives 30,130; false positives 6,870; false negatives 1,266; true positives 44,066. Validation FPR 4.98% and recall 90.96%. The 73,791-flow nonmatching test subset yielded recall 96.72% and FPR 18.10%; it is not independent.

## Explainability and responsible use

Validation SHAP and permutation importance both ranked source TTL highly. Removing TTL-related features did not fix false positives. Official-test protocol FPR ranged substantially across eligible slices, and attack-family recall was lowest for Fuzzers (81.39%, n=6,062). No demographic information exists. Audit operational groups and sample sizes rather than claiming demographic fairness. A stricter threshold lowers false alerts but increases missed attacks. The exploratory benchmark cannot establish a production operating threshold.

## Limitations and governance

The 2015 lab data, repeated patterns, non-temporal split, limited tuning and changed training distribution limit generalization. Require contemporary authorized data, independent evaluation, measured workload, privacy controls, analyst review, drift and subgroup monitoring, and rollback prior to rollout. No automatic enforcement. Do not load untrusted serialized model files.

See [final report](../reports/Final_Capstone_Report.md), [reference metrics](../reports/benchmark/) and [reproducibility guide](REPRODUCIBILITY.md).
