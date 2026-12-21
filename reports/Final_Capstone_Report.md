# CyberShield AI
## Network Traffic Anomaly and Intrusion Detection Using Machine Learning
**Domain:** Cybersecurity | **Capstone final report**

> Academic research prototype. All measured results are from the supplied UNSW-NB15 benchmark. No organizational production data, realized financial benefit or deployed security system is claimed.

## Executive summary

CyberShield AI studies whether machine learning can support network intrusion detection while keeping false alerts manageable for security analysts. The primary task is supervised binary classification, with normal-only Isolation Forest as a complementary novelty-detection benchmark. Six model configurations were evaluated on the official UNSW-NB15 partition after development-only fitting and validation-based threshold selection.

XGBoost was selected on validation because it attained the highest recall (90.96%) subject to a maximum false-positive rate (FPR) of 5% (actual 4.98%). On the official 82,332-flow test set, it detected 97.21% of attack flows, achieving 90.12% accuracy, 86.51% precision, 91.55% F1, 0.9846 ROC-AUC and 18.57% FPR. Four of six research targets were met. Random Forest had slightly better accuracy and F1 on the official test, but the selection rule was fixed on validation, not test.

SHAP and permutation importance identified source time-to-live (TTL) as a dominant predictor. Network operational audits detected meaningful variation in false alerts and detection rates. A stricter validation-fixed threshold reduced official-test FPR to 4.02%, but reduced recall to 90.93%. Removing TTL-related features did not improve FPR. Results demonstrate promising benchmark discrimination, but a deployment decision requires independent contemporary evaluation, further calibration and human oversight.

## 1. Problem understanding and framing

Security operations centers must investigate suspicious traffic without overwhelming analysts or missing important attack activity. Signature-based detection and statistical approaches are complementary. The project aims to identify suspected attack flows and produce a prioritizable score for human review.

**Research questions**

1. Which flow characteristics contribute most to malicious-flow classification?
2. Which candidate model provides the strongest recall under a validation FPR constraint?
3. How does a normal-only novelty detector compare to supervised models?
4. How do errors vary across operational traffic groups and attack families?
5. Can alternative thresholds or feature removal reduce false alerts without unacceptable detection loss?

The unit of analysis is one network-flow record. Label 0 represents normal traffic, and label 1 represents an attack. Model input excludes identifier, target, and ground-truth attack family. A score is a decision aid, not proof of malicious behavior or a calibrated probability. Intended users are analysts and administrators who can assess contextual evidence.

**Prespecified technical success criteria:** accuracy ≥90%, precision ≥90%, recall ≥95%, F1 ≥90%, ROC-AUC ≥0.95 and FPR ≤5%. Average precision is reported as another ranking measure. Business impact must be assessed prospectively using an organizational baseline of investigation time, false-alert workload and security outcomes.

## 2. Dataset understanding

The project uses the official training and testing CSV partitions from the [UNSW-NB15 dataset](https://research.unsw.edu.au/projects/unsw-nb15-dataset). This is historical controlled laboratory data, with nine categories of attacks. The specific partition files contain 45 columns, including 42 candidate predictors (39 numeric, three categorical).

| Partition | Flows | Normal | Attack | Attack share |
|---|---:|---:|---:|---:|
| Original training | 175,341 | 56,000 | 119,341 | 68.06% |
| Official testing | 82,332 | 37,000 | 45,332 | 55.06% |

Predictors describe duration, state, protocol, service, packets, bytes, timing, load, losses, and connection-count indicators. The binary target and attack family are labels, not predictors. Step 2 produced a data dictionary covering every variable, missing value and distribution summaries, data quality audit, partition overlap, attack counts and an outlier screen. No missing or infinite entries were found in the inspected original partitions. The two CSV byte hashes are recorded in the dataset guide and reference configuration.

The benchmark is deliberately attack-rich; its prevalence is not an estimate of operational network conditions. Data are not a representative sample of today's organization-specific traffic. For usage conditions and five dataset-author-requested publications see [Dataset and provenance](../docs/DATASET.md).

## 3. Preprocessing, EDA and feature engineering

### 3.1 Cleaning and partitioning

The official test set was retained unchanged. Training predictor hashes identified 229 patterns associated with conflicting labels; 940 training rows belonging to those patterns were removed. A further 73,590 duplicate training predictor vectors were removed. The resulting 100,811 unique nonconflicting flows were split 75:25 using stratification, seed 42.

| Stage | Rows | Normal | Attack |
|---|---:|---:|---:|
| Cleaned training | 100,811 | 51,661 | 49,150 |
| Development | 75,608 | 38,746 | 36,862 |
| Validation | 25,203 | 12,915 | 12,288 |
| Official test | 82,332 | 37,000 | 45,332 |
| Nonmatching test subset | 73,791 | 35,528 | 38,263 |

The development and validation sets do not share identical predictor patterns. An additional 8,541 official test flows matched patterns from the original training set, so performance was also reported on the 73,791-flow nonmatching subset. That subset is still part of the same benchmark, not an independent dataset. Removing duplicates changes the weighting of frequent patterns; removing conflicting labels changes the learning population. Rare but valid extreme observations should not automatically be removed: diagnostics identify outliers and motivate review, rather than treating every extreme as erroneous.

### 3.2 Features and transformations

The development analysis examined distributions and pairwise correlations. Destination packet and byte counts were strongly associated (Spearman rho ≈0.963), supporting investigation of redundant information and reduced feature representations. Seven derived predictors were constructed:

| Engineered feature | Interpretation |
|---|---|
| total_bytes | Bidirectional byte volume |
| total_packets | Bidirectional packet count |
| avg_packet_bytes | Bytes divided by packets, denominator clipped to at least one |
| source_byte_share | Proportion of bytes sent from source, denominator clipped to at least one |
| loss_ratio | Combined source/destination packet loss divided by total packets, denominator clipped |
| total_load | Combined source/destination load |
| duration_band | Very short, short or long flow, using fixed duration thresholds |

The 42 raw predictors became 49 after feature engineering. Development-fitted preprocessing standardized numeric data and one-hot encoded categorical data, with imputation safeguards and unknown categories ignored. The full encoded feature space contained 77 columns. ANOVA selected 60 columns and PCA produced 20 components (97.42% explained variance). The latter describes retained input variance, not predictive accuracy. Model comparison included both logistic regression alternatives.

## 4. Model implementation and evaluation

### 4.1 Methods and selection

Development-only fitting and stratified validation were used to examine a limited 10-trial candidate search: Logistic Regression, Random Forest, XGBoost and Isolation Forest, plus ANOVA and PCA Logistic Regression variants. Each candidate's threshold was chosen to maximize validation attack recall under FPR ≤5%. Average precision served as a tie-breaker. Isolation Forest was fitted only on normal development flows and used labels only for validation threshold selection. This comparator was not fully unsupervised end to end.

XGBoost with 120 trees, maximum depth 7, learning rate 0.12, subsample 0.85 and column sample 0.85 was selected. Its validation recall (90.96%) exceeded Random Forest (90.63%), subject to comparable FPR limits (4.98% and 4.99%, respectively). The locked threshold was 0.6229332089424133. No test score was used to select the original champion.

### 4.2 Official-test benchmark

| Model | Accuracy | Precision | Recall | F1 | ROC-AUC | FPR |
|---|---:|---:|---:|---:|---:|---:|
| Logistic Regression | 87.91% | 87.00% | 91.76% | 89.32% | 0.9652 | 16.79% |
| Random Forest | 90.35% | 87.21% | 96.64% | 91.68% | 0.9820 | 17.36% |
| **XGBoost (selected)** | **90.12%** | **86.51%** | **97.21%** | **91.55%** | **0.9846** | **18.57%** |
| Isolation Forest | 73.09% | 86.67% | 60.41% | 71.20% | 0.8226 | 11.38% |
| Logistic + ANOVA | 87.59% | 86.96% | 91.14% | 89.00% | 0.9632 | 16.75% |
| Logistic + PCA | 80.62% | 85.95% | 77.46% | 81.49% | 0.9098 | 15.52% |

![Candidate model comparison](benchmark/04_model_comparison.png)

The original XGBoost test average precision was 0.9886. Recall and ROC-AUC were strongest among the tested configurations, while Random Forest had slightly higher accuracy and F1. The Isolation Forest model had lower FPR but missed many attacks at its validation-fixed threshold. Neither ANOVA nor PCA improved full logistic regression on the test metrics, and high PCA input variance retention did not imply high detection performance.

Selected XGBoost confusion matrix (attack is the positive class):

| Actual / predicted | Normal | Attack |
|---|---:|---:|
| Normal | 30,130 (TN) | 6,870 (FP) |
| Attack | 1,266 (FN) | 44,066 (TP) |

Accuracy = (TP+TN)/N, precision = TP/(TP+FP), recall = TP/(TP+FN), F1 = harmonic mean of precision and recall, and FPR = FP/(FP+TN). ROC-AUC measures ranking across thresholds, not the live alert workload.

### 4.3 Target achievement and robustness

| Criterion | Target | Actual | Outcome |
|---|---:|---:|---|
| Accuracy | ≥90% | 90.12% | Met |
| Precision | ≥90% | 86.51% | Not met |
| Recall | ≥95% | 97.21% | Met |
| F1 | ≥90% | 91.55% | Met |
| ROC-AUC | ≥0.95 | 0.9846 | Met |
| FPR | ≤5% | 18.57% | Not met |

![Validation-to-test FPR shift](benchmark/05_fpr_shift.png)

Validation-constrained FPR did not transfer: 4.98% on validation vs 18.57% on official test. The nonmatching subset returned 96.72% recall, 18.10% FPR and ROC-AUC 0.9824, demonstrating that the FPR problem remains after removing exact training-pattern matches. Potential explanations include partition differences and changed training weights. These are plausible explanations, not proof of the cause. The test threshold should not be retuned to meet research targets. An independent contemporary labeled test is essential.

## 5. Explainability, ethical AI and bias audit

### 5.1 Explainability

Tree SHAP was evaluated on 500 validation flows. Source TTL (`sttl`) was the dominant feature by mean absolute SHAP value (4.3374 log-odds), followed by `ct_state_ttl` (0.7603), `ct_srv_dst` (0.4427), destination bytes (0.3390), and `ct_srv_src` (0.2151). A validation permutation experiment on 2,000 flows with three repeats independently ranked `sttl` first (mean average-precision drop 0.2217). Partial dependence and local explanation examples were additional diagnostics. These methods provide associational descriptions, not causal explanations.

![Ranked SHAP importance](benchmark/02_shap_importance.png)

The strong TTL dependence may constrain generalization when network configurations or collection practices change. This motivated a TTL feature-removal experiment.

### 5.2 Operational fairness

No human demographic attributes were supplied. The audit therefore measures disparities across network protocol, application service, duration and volume groups, not demographic fairness. Group error rates were stratified by support; groups with at least 100 rows were eligible for alert-rate comparisons, and at least 30 positives and 30 negatives were required for odds-style comparisons. Wilson intervals were used descriptively; dependence between repeated flows limits their interpretation.

| Operational dimension | Equal-opportunity gap (TPR range) | Equalized-odds-style gap (maximum of TPR/FPR range) |
|---|---:|---:|
| Protocol | 6.41 pp | 29.95 pp |
| Service | 7.18 pp | 27.18 pp |
| Duration | 7.57 pp | 30.56 pp |
| Volume | 7.02 pp | 29.57 pp |

On the official test for example, UDP FPR was 29.95%, TCP FPR was 15.95%, HTTP FPR was 23.05%, and DNS FPR was 0.03%. Protocol and service are distinct dimensions. Differences may reflect traffic mix and underlying prevalence as well as prediction error. Attack-family recall was lowest for Fuzzers (81.39%, n=6,062). Worms had 100% detection in only 44 examples; estimates of scarce attack families remain uncertain. Do not interpret these slices as discrimination against people.

### 5.3 Mitigation experiments

Two alternatives were fixed using development and validation, then compared descriptively on the already-inspected official test set.

| Experiment | Validation recall / FPR | Test precision | Test recall | Test FPR | Test FP | Test FN |
|---|---|---:|---:|---:|---:|---:|
| Original baseline | 90.96% / 4.98% | 86.51% | 97.21% | 18.57% | 6,870 | 1,266 |
| Stricter threshold | 75.64% / 1.00% | 96.52% | 90.93% | 4.02% | 1,486 | 4,112 |
| TTL ablation | 90.97% / 4.99% | 86.12% | 96.48% | 19.05% | 7,047 | 1,594 |

![Mitigation trade-off](benchmark/07_alert_tradeoff.png)

The stricter threshold (0.881808) reduced false positives by 5,384 (78.37%), but generated 2,846 additional false negatives. TTL ablation removed `sttl`, `dttl` and `ct_state_ttl`, with re-fitting on development and threshold selection on validation; official-test FPR did not improve. The comparison is exploratory because the official benchmark had already been inspected. Keep the original model as the research baseline rather than selecting a production operating strategy on the same test set. Use independent contemporary data to evaluate alternatives.

## 6. Business communication and proposed operating model

### 6.1 Illustrative workload scenario

Per 1,000 legitimate flows, the baseline produces approximately 185.68 false alerts versus 40.16 under the stricter threshold. If each false alert takes two minutes to investigate and an analyst-hour is assumed to have a ₱300 gross labor-value equivalent, the difference is 4.85 hours, or approximately ₱1,455 per 1,000 legitimate flows. These assumptions are hypothetical, not measured organizational costs or realized savings. They exclude true-alert review, incident losses, batching and deployment costs. Per 1,000 attack flows, missed detections increase from about 28 to 91. A threshold decision must include the potential harm of missed threats.

### 6.2 Proposed implementation and controls

- **Planning:** confirm data-owner authorization, privacy scope, log retention, baseline workload and a named accountable security lead.
- **Shadow evaluation:** process authorized flow features without blocking traffic. Present scores and explanation context to human analysts.
- **Independent testing:** collect independently adjudicated outcomes, monitor attack recall, precision, FPR, subgroup rates, aggregate workload and drift. Validate model and threshold on a time-separated data sample.
- **Governance decision:** approve a monitored pilot only if agreed technical and operational criteria are met, with access restrictions, review logs, versioned configuration and rollback. Otherwise recalibrate or suspend.

The proposed dashboard and operational workflow are conceptual. No production network integration, automatic containment, service-level guarantee or financial return has been established.

## 7. Reproducibility and recommended repository structure

The original workflows are documented in the completed Step 01–05 Jupyter notebooks. The GitHub repository includes project overview, requirements, a data guide, utility code under src, model card, final report, reviewed aggregate benchmark tables and the two Step 6 presentations. Download the exact official CSVs independently and execute the notebooks in ascending order with seed 42. Step 4 writes versioned models, a split manifest and predictions; Step 5 verifies hashes and baseline predictions before further analysis. The reference model and mitigation tables are stored separately for comparison against reruns. See [Reproducibility guide](../docs/REPRODUCIBILITY.md).

Software versions recorded in the original analyses: NumPy 2.3.5, pandas 2.2.3, scikit-learn 1.8.0, XGBoost 3.1.3, joblib 1.5.3, SHAP 0.50.0 (Step 5). Python versions differed between the original analyses (Step 4: 3.13.5; Step 5: 3.12.16); the recommended shared rerun environment is Python 3.12. The notebook outputs were executed in earlier steps, but a completely new installation of every requirement and full Step 01–05 rerun should be performed and documented before submission.

Data, row-level records and model binaries are excluded from public Git by default. Only reviewed aggregate evidence, code, documentation and presentations should be published; no real organizational network data is present. Follow dataset conditions and institutional rules.

## 8. Conclusion

CyberShield AI demonstrated the ability to classify malicious flows on a benchmark with strong recall and ranking performance. Although the baseline achieved four research targets, its official-test FPR exceeded the 5% goal and precision was below 90%. Explainability and fairness work identified reliance on source TTL and group-level disparities, while the stricter-threshold experiment clarified the cost of reducing false alerts. The model is not ready for operational deployment based on these results alone. The defensible next step is an independently evaluated, human-reviewed pilot using authorized and contemporary traffic.

## References and supporting evidence

- [UNSW Research dataset overview and required publication bibliography](../docs/DATASET.md).
- Step 4: [archived model metrics](benchmark/model_metrics.csv), [reference selection](benchmark/validation_leaderboard.csv), [target check](benchmark/target_check.csv), [training config summary](benchmark/training_config.json), [cleaning audit](benchmark/cleaning_audit.json), [partition summary](benchmark/partition_summary.csv), [attack recall](benchmark/attack_recall.csv).
- Step 5: [archived mitigation results](benchmark/mitigation_metrics.csv), [fairness gaps](benchmark/fairness_gaps.csv), [SHAP feature importance](benchmark/shap_importance.csv), [permutation importance](benchmark/permutation_importance.csv), [audit configuration](benchmark/audit_metadata.json).
- Steps 1–5: completed numbered notebooks, Step 2 data dictionary and project-generated reports; Step 6 technical and business PowerPoint presentations.

**Generative AI acknowledgement:** ChatGPT assisted with project framing, implementation, explanation, documentation and presentation drafting. Metrics and figures in this report are derived from executed notebook outputs. The project author is responsible for checking numerical reproducibility, interpretation, attribution and compliance with the institution's disclosure policy.
