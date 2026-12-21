# Step 8 addendum - FastAPI deployment and MLOps

## Scope

To align more closely with the assignment's listed local deployment frameworks, CyberShield AI
adds a FastAPI service. The API-backed Streamlit client is separate from the original
offline Streamlit application. Both reuse the trusted Step 4 XGBoost bundle and exact seven
engineered features; no retraining, live traffic capture or automated containment is claimed.

## Implemented deliverables

| Requirement | Implementation |
|---|---|
| Local deployment | FastAPI with health, model, batch inference and history routes; OpenAPI documentation |
| Reproducible environment | Supplemental requirements, reference-compatible core pins, runtime capture script, Dockerfile and .dockerignore |
| Config-driven runs | Versioned TOML settings for limits and default/simulation cutoff; CLI and API share service |
| Experiment tracking | Private local SQLite run ledger, run IDs, model and configuration fingerprint, cutoff, quality and aggregate metrics |
| CI checks | GitHub Actions workflow with targeted Ruff lint, pip check and automated tests |
| Basic monitoring | Run history, input quality, score histogram, latency and retrospective performance |
| Versioning / rollback | Git code history, model and configuration SHA-256, private backup and rollback procedure in deployment guide |
| Demo media | User-recorded local API and dashboard screencast; not yet included |
| Cloud | Optional; not implemented |

Do not treat the local SQLite tracker as an MLflow or Weights & Biases implementation.
Do not claim that the Dockerfile was built or that GitHub Actions passed before actual verification.
The existing reference benchmark and local reproduction limitations remain unchanged.
See [FastAPI Deployment Guide](../docs/FASTAPI_DEPLOYMENT_GUIDE.md).

## Package verification (archived reference environment)

The package was checked using the previously archived XGBoost model and reference-compatible
Python 3.12 runtime. Targeted Ruff checks and all twelve unittest tests passed, including the
original full official-test inference comparison and five new API tests. FastAPI's local and
CSV endpoints scored all 82,332 official test flows and produced the archived baseline
confusion counts (TN 30,130; FP 6,870; FN 1,266; TP 44,066, 50,936 predicted anomaly alerts).
The API-backed dashboard was exercised against a running loopback Uvicorn server: baseline
and 0.90 simulation runs returned successful responses and separate tracked run records.
At 0.90 the archived artifact flagged 41,986 flows (not the author's local-run value).
The CLI configuration-driven run and actual runtime version capture also executed.

This validates the supplied package in the archived reference environment, not deployment of
the author's different local model. Repeat on Windows, retain the author's local evidence,
and check CI after pushing. Docker engine was unavailable in the package verification
environment; the Dockerfile is supplied but has not been built or run. The video remains
a separate deliverable. No cloud or production deployment is claimed.

## Local Deployment Verification — 21 December 2026

- FastAPI backend and Streamlit frontend successfully executed on Windows.
- Official test dataset: 82,332 network traffic records.
- Saved model threshold: 0.622752845287323.
- Accuracy: 90.13%; precision: 86.53%; recall: 97.20%; FPR: 18.54%.
- Custom threshold simulation (0.902): 41,843 predicted alerts.
- SQLite-based experiment tracking and monitoring successfully verified.
- Windows SQLite connection cleanup issue resolved.
- Automated tests: 12 passed, zero errors.
- Selected Ruff lint checks: passed.
- Docker configuration provided; container execution not yet verified.
- GitHub Actions deployment CI succeeded (commit e784b04, duration 1 minute). One non-fatal Node.js deprecation warning was reported.
- Deployment is intended for offline analysis and human review.
