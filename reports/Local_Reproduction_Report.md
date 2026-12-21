# Local reproduction report — CyberShield AI

**Purpose:** supplement the original capstone benchmark report with the submitter's locally rerun Step 4 and Step 5 results. The original reference artifacts remain unchanged under `reports/benchmark/`. This report uses the two local metrics CSVs supplied after the first repository verification; it does not claim a fresh independent training execution or confirm the cause of numerical differences.

## Result

All 18 Step 4 rows and all 9 Step 5 rows passed the confusion-matrix arithmetic check for accuracy, precision, recall, F1 and false-positive rate (FPR). Class denominators and thresholds within each model/experiment were consistent. Step 5 baseline exactly matched the locally saved Step 4 XGBoost results across validation, the official test and the nonmatching test subset, including both threshold and confusion counts.

Numerical differences exceeded the original absolute tolerance of 0.0005 in 47 of 189 metric cells across seven metrics (28 of 126 in Step 4; 19 of 63 in Step 5). The largest difference was 0.017561 in Isolation Forest's validation F1 (1.7561 percentage points). The largest mitigation difference was 0.003685 in TTL ablation's nonmatching-test recall (0.3685 percentage points). Accordingly, **strict numerical replication was not achieved within the original tolerance**. This threshold was retained rather than enlarged after observing the results.

## Baseline and tightly scoped conclusions

XGBoost remains the validation-selected baseline: it achieved 90.83% validation recall at 4.9942% FPR with a frozen threshold of 0.6227528453, ahead of Random Forest at 90.63% recall and 4.9864% FPR. All decisions remain based on validation, not the test benchmark.

| XGBoost official test, 82,332 flows | Archived reference | Local rerun | Target | Local outcome |
|---|---:|---:|---:|---|
| Accuracy | 90.12% | 90.13% | ≥90% | Met |
| Precision | 86.51% | 86.53% | ≥90% | Unmet |
| Recall | 97.21% | 97.20% | ≥95% | Met |
| F1 | 91.55% | 91.55% | ≥90% | Met |
| ROC-AUC | 0.9846 | 0.9848 | ≥0.95 | Met |
| FPR | 18.57% | 18.54% | ≤5% | Unmet |
| Average precision | 0.9886 | 0.9888 | Report | — |

Reference confusion counts: TN 30,130; FP 6,870; FN 1,266; TP 44,066.

Local confusion counts: TN 30,142; FP 6,858; FN 1,271; TP 44,061.

The local nonmatching test subset produced recall 96.71%, FPR 18.04%, and ROC-AUC 0.9826. The original and local runs both met four of six technical targets and confirm the benchmark FPR problem. Random Forest still has the highest official-test accuracy and F1 among the six evaluated configurations.

### Local official-test model comparison

| Model | Accuracy | Precision | Recall | F1 | ROC-AUC | FPR |
|---|---:|---:|---:|---:|---:|---:|
| Logistic regression | 87.94% | 87.05% | 91.74% | 89.33% | 0.9651 | 16.72% |
| Random forest | 90.35% | 87.21% | 96.64% | 91.68% | 0.9820 | 17.36% |
| XGBoost | 90.13% | 86.53% | 97.20% | 91.55% | 0.9848 | 18.54% |
| Isolation forest | 73.58% | 86.78% | 61.36% | 71.89% | 0.8205 | 11.45% |
| Logistic + ANOVA | 87.60% | 86.96% | 91.14% | 89.00% | 0.9632 | 16.74% |
| Logistic + PCA | 80.62% | 85.95% | 77.46% | 81.49% | 0.9098 | 15.52% |

## Mitigation comparison

| Local official test | Threshold | Precision | Recall | FPR | FP | FN |
|---|---:|---:|---:|---:|---:|---:|
| Original baseline | 0.622753 | 86.53% | 97.20% | 18.54% | 6,858 | 1,271 |
| Stricter threshold | 0.879919 | 96.53% | 90.92% | 4.01% | 1,483 | 4,118 |
| TTL ablation | 0.614263 | 86.10% | 96.79% | 19.14% | 7,081 | 1,453 |

Compared to the local baseline, the stricter threshold avoided 5,375 false-positive flows (78.38%) but resulted in 2,847 additional missed attack flows. TTL ablation again failed to improve official-test FPR. Both original findings remain consistent in direction and practical interpretation. The stricter threshold was chosen on validation; the reused benchmark does not justify selecting a production threshold. All claims remain offline and exploratory.

Using the original hypothetical business scenario (two minutes per false alert, ₱300 per analyst hour), the local FPR difference translates to approximately 145.27 fewer false alerts per 1,000 legitimate flows, about 4.84 fewer analyst review hours, and about ₱1,453 of illustrative gross labor-value equivalent. Missed attack flows would increase. This is not a realized saving, net ROI, or justification to adopt the stricter threshold.

## Documentation and verification

The exact environment causing differences is not established from the two CSVs. Python versions, dependency versions, numerical threading, hardware and other implementation details may contribute, but none was verified as the cause. Verify input hashes separately and record the local Python and dependency versions. Do not change original metric files or relax the tolerance to disguise a discrepancy. The updated verification utility distinguishes internal integrity and qualitative findings from the existing optional strict numerical comparison.

For Step 5 subgroup and explainability results, the supplied local CSVs alone cannot verify local SHAP rankings, fairness gaps or attack-family metrics. Retain the original figures as **archived reference results** unless the corresponding local audit files are assessed and substituted consistently. No demographic fairness or production performance claim is made.

**Submission wording:** Local saved results were internally consistent and preserved the original validation-based model selection, four-of-six target outcome, and mitigation trade-offs. Strict numerical agreement within 0.0005 was not achieved for every metric. Archived and local results are provided separately, with differences disclosed. These checks do not prove independent retraining or generalization.

## Evidence

- [Original Step 4 benchmark](benchmark/model_metrics.csv)
- [Original Step 5 benchmark](benchmark/mitigation_metrics.csv)
- [Local Step 4 results](local_reproduction/model_metrics.csv)
- [Local Step 5 results](local_reproduction/mitigation_metrics.csv)
- [All 189 reference/local metric comparisons](local_reproduction/metric_differences.csv)
