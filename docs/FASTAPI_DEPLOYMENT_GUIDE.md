# Enhanced Step 8 - FastAPI deployment and MLOps

This add-on complements the original Streamlit dashboard (app.py) and Step 8 notebook.
It implements the assignment's specifically listed FastAPI framework, using the existing
trusted Step 4 model and fitted preprocessing; no retraining or raw dataset redistribution.

## 1. Install in the known-working training environment

Extract this pack into the existing CyberShield_AI root. These are additional files; the
original app.py, requirements.txt, requirements-deployment.txt, notebooks and models remain.
Activate the same Python environment used for the saved model (Anaconda in the author's case).
Python 3.11+ is required for tomllib; Python 3.12 is the reference container environment.

```bash
python -m pip install --dry-run -r requirements-api.txt
python -m pip install -r requirements-api.txt
python -m pip check
```

Review proposed package changes first; if there is a conflict with the training environment,
use a compatible cloned environment, rather than upgrading/downgrading core ML versions.
The previous Streamlit UI requirements are still needed to run the new API client.

## 2. Run local checks before starting the server

```bash
python -m ruff check --select E9,F63,F7,F82 api.py app_api.py src/inference.py src/monitoring.py src/deployment.py src/experiment_tracking.py src/run_experiment.py src/capture_runtime.py tests/
python -m unittest discover -s tests -v
```

The tests include the original notebook-model inference tests, five API tests on invented
data/fake estimators, schema and limit rejection, and aggregate tracking. The original
official-test integration comparison runs when the trusted local artifact and test data are
present; absence of these files skips it. Do not loosen its tolerance.

## 3. Run the API (Git Bash terminal 1)

From the project root, with the compatible environment activated:
```bash
python -m uvicorn api:app --host 127.0.0.1 --port 8000
```

- http://127.0.0.1:8000/docs - interactive OpenAPI documentation.
- GET /health - readiness and actual artifact fingerprint.
- GET /v1/model - model identity, saved/configured cutoff, limits and configuration fingerprint.
- POST /v1/predict/local - score the independent locally stored official test CSV. In Swagger UI,
  leave the optional threshold blank, then Try it out > Execute. It uses the configured default.
- POST /v1/predict/csv - send the raw UTF-8 CSV body with Content-Type: text/csv. It must have all
  42 required fields. Optional labels are for evaluation only.
- GET /v1/runs - recent successful aggregate runs.

For a direct terminal check:
```bash
curl http://127.0.0.1:8000/health
curl -X POST "http://127.0.0.1:8000/v1/predict/local"
curl -X POST "http://127.0.0.1:8000/v1/predict/local?threshold=0.9"
curl http://127.0.0.1:8000/v1/runs
```

The service must not be exposed externally; no authentication or production traffic ingestion
is implemented. Only deserialize trusted models you generated locally. The SHA-256 identifies
the artifact; it is not proof of trust unless compared with an independently trusted digest.

## 4. Run the API-backed dashboard (Git Bash terminal 2)

Activate the same compatible environment in the second terminal:
```bash
python -m streamlit run app_api.py --server.address 127.0.0.1 --server.port 8502
```

Open http://localhost:8502. The UI calls FastAPI, rather than independently loading a model.
Analyze the local test dataset at the configured default; compare a custom cutoff of 0.900.
Run each setting to store a distinct tracked experiment. All alerts are predicted anomalies,
not verified incidents. The original offline app.py at port 8501 remains an alternative.

## 5. Configuration-driven runs and tracking

The version-controlled `configs/deployment.toml` declares default cutoff ("saved"),
simulation cutoffs, limits, local-test permission, and optional trusted artifact digest.
Changes to the server configuration require stopping/restarting the API. Keep custom test
cutoffs as simulations. Never choose a new deployment cutoff from test-label results.

CLI experiments use the same code and local SQLite ledger:
```bash
python -m src.run_experiment --config configs/deployment.toml --threshold saved
python -m src.run_experiment --config configs/deployment.toml --threshold 0.9
```

Successful runs in `runs/deployment_runs.sqlite3` persist run ID, UTC, config hash, model hash,
runtime versions, source type, threshold, flow/alert counts, data quality and retrospective
metrics. /v1/runs and dashboard history show the data. This is an implemented lightweight
local experiment tracker, not an MLflow or W&B server. No filenames, raw records, individual
scores/labels or credentials are stored in the ledger. The entire runtime runs/ directory
(except its .gitignore) is ignored by Git. HTTP/server logs may contain request details; retain
them only locally as needed. No independent drift detector or auto-retraining is implemented.

## 6. Docker (optional execution, Dockerfile included)

Dockerfile and .dockerignore reproduce the API reference environment and exclude data,
trained models, Git history and run records from the image. Docker was not available in the
package verification environment, so a container build/run has not been validated.

**Important:** joblib serialization is version-dependent. The default container requirements
represent the archived reference model environment, not necessarily the author's local
artifact. Capture the actual training runtime versions first:
```bash
python -m src.capture_runtime
docker build --build-arg CORE_REQUIREMENTS=runs/requirements-runtime-local.txt -t cybershield-api .
```

The captured exact core version pins are not a fully resolved cross-platform lock.
The base image uses Python 3.12; if your artifact is from a different Python version, use an
appropriate compatible base image after assessing package availability, or regenerate a trusted
artifact in the reference environment and keep that separate from the local result. If
install/load fails, document it; do not claim a successful Docker deployment.

For Git Bash on Windows with Docker Desktop running, bind the authorized local artifacts read-only,
and the private runs directory writable. Run from the project root:
```bash
MSYS_NO_PATHCONV=1 docker run --rm -p 127.0.0.1:8000:8000 \
  --mount "type=bind,source=$(pwd -W)/models,target=/app/models,readonly" \
  --mount "type=bind,source=$(pwd -W)/data,target=/app/data,readonly" \
  --mount "type=bind,source=$(pwd -W)/runs,target=/app/runs" cybershield-api
```

Stop a native API on port 8000 before container launch. Verify /health, score the local test
set, compare its confusion counts to your saved Step 4 output, and document whether it passes.
Docker does not need to run for the required native FastAPI demo.

## 7. Versioning, monitoring and rollback

- Git commit identifies code/config. The SHA-256 identifies each exact model artifact and config.
  Back up the trusted prior artifact and its dependency versions privately outside Git; hash it.
- Optional fingerprint pin: record its verified SHA-256 in a local config for validation before
  deserialization; never use an unknown/untrusted joblib file. Keep the shared config portable.
- Monitor batch validation failures, unknown category rates, missing values, alert rate, runtime,
  precision/recall/FPR where labels exist. If schema/latency/alert burden or review limits fail,
  pause the demo/inference workflow and inspect authorized data. Prospective production criteria
  and drift baselines must be validated before any real pilot.
- Rollback: stop the service, restore the verified prior model and compatible runtime/configuration,
  run tests and compare saved predictions, then restart only after authorized review.
  Never replace the research baseline from test simulations.
- GitHub Actions workflow runs lint, dependency checks and tests on pushes and PRs. It uses
  synthetic data for API tests and cannot verify private model/data equivalence. The one actual
  artifact integration test skips if these remain excluded. Check the GitHub Actions result after push.

## 8. Stage and publish only reviewed additions

```bash
git add api.py app_api.py requirements-api.txt requirements-container.txt Dockerfile .dockerignore
git add configs/deployment.toml src/deployment.py src/experiment_tracking.py src/run_experiment.py src/capture_runtime.py
git add tests/test_api.py runs/.gitignore .github/workflows/deployment-ci.yml
git add docs/FASTAPI_DEPLOYMENT_GUIDE.md reports/FastAPI_MLOps_Addendum.md
git diff --cached --stat
git commit -m "feat: add FastAPI deployment and MLOps automation"
git push origin main
```

Perform local acceptance and review before committing. Add a link to the new guide in README.
Do not publish run databases, private model artifacts, raw CSVs or individual prediction data.
The optional cloud deployment is not implemented.
