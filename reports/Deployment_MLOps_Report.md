# Step 8 — Deployment and MLOps
## CyberShield AI
**Scope:** Offline academic network traffic anomaly detection prototype.

### Objective
Operationalize the selected Step 4 XGBoost classifier in a local Streamlit application. A human analyst can review predicted anomalous flows, score distributions and retrospective error metrics. The prototype does not capture live traffic, automatically block it, or deploy to production.

### Architecture
Authorized UNSW-NB15-format CSV → 42-feature schema validation → seven engineered features as in Step 4 → saved fitted preprocessor → trusted XGBoost artifact → thresholded model scores → analyst review and aggregate monitoring. Labels and attack categories are excluded from predictors; supplied labels are used only for retrospective evaluation.

### Controls
- Local loopback server, no external service dependencies at runtime; Streamlit usage reporting disabled.
- Model provenance: SHA-256 digest, software versions and saved threshold displayed. Only locally trusted Step 4 joblib artifact is accepted.
- Input quality: missing columns, malformed numeric values, negative values, duplicates in headers and oversized batches have explicit handling. Missing values use the fitted imputation procedures. Unknown categorical values use the fitted encoder. Duplicate flows are counted, not removed.
- A custom threshold is a simulation only. The saved Step 4 validation cutoff remains the reference.
- Aggregate monitoring includes volume, flagged count, alert rate, runtime, data quality and, when labels are valid, retrospective metrics. It is not a statistical drift detection or auto-retraining system.
- No raw records are saved by the app. Results exist in local session memory; only a user-initiated aggregate JSON export is provided.

### Validation plan
Run the automated tests and notebook 08 using the author's existing model and test file. Compare scores and predictions to saved local Step 4 per-flow evidence, when available, and check that the dashboard displays the same saved cutoff and confusion counts. Keep local results separate from archived benchmark charts. Do not claim the author's final local validation until those checks have been performed.

### Deployment readiness and limitations
This step adds an executable proof of concept, model provenance and monitoring checks. The model was evaluated on a historical benchmark and has documented false-positive rate shift and TTL dependence. The original reference run and the author's local rerun reproduced the main conclusions, but exact numerical replication across environments was not met. No production readiness or independent generalization is established. Future work requires independent, authorized recent data, calibrated incident triage, access controls, drift baselines and rollback criteria before a controlled pilot.

See [deployment guide](../docs/DEPLOYMENT_GUIDE.md) and [final capstone report](Final_Capstone_Report.md).

### Implementation verification (archived reference environment)
The source package was checked against the archived Step 4 model and its 82,332 official test records in a separate reference-compatible environment (Python 3.12.16, scikit-learn 1.8.0, XGBoost 3.1.3, joblib 1.5.3, Streamlit 1.51.0). All seven automated tests passed. The maximum absolute score difference from saved reference predictions was approximately 2.98e-8; all predicted classes matched. The reference dashboard produced TN 30,130; FP 6,870; FN 1,266; TP 44,066. App-level tests checked startup, the complete batch, and custom threshold interaction. These are package verification results, not a new local rerun or proof of Windows deployment. Repeat acceptance checks in the author's local environment, which has a different model artifact and library versions.

### Local Deployment Validation Results

The CyberShield AI deployment prototype was successfully validated using the locally trained XGBoost model and the official UNSW-NB15 test dataset containing 82,332 network traffic records. The integration test confirmed matching record identifiers, prediction scores within an absolute tolerance of 0.00001, and identical classifications compared with the saved local Step 4 predictions.

At the validation-selected threshold of 0.622753, the deployed model generated 50,919 predicted anomaly alerts, achieving 97.20% recall and an 18.54% false-positive rate. A simulated threshold of 0.90 reduced the number of alerts to 41,918 and the false-positive rate to 2.96%, while reducing recall to 90.05%.

These results demonstrate successful local inference integration and the operational trade-off between detection sensitivity and alert workload. The application remains an offline proof of concept and does not establish production readiness or exact numerical replication across different training environments.
