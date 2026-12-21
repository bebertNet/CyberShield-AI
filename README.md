# CyberShield AI
### Network Traffic Anomaly and Intrusion Detection Using Machine Learning

An offline cybersecurity capstone prototype that evaluates machine learning for distinguishing malicious and legitimate network flows. The project supports human-reviewed security alerts; it does not block traffic or monitor a live network.

**Domain:** Cybersecurity · **Dataset:** UNSW-NB15 · **Primary task:** Binary classification · **Complementary task:** Normal-only novelty detection

## Research results at a glance

**Selected model: XGBoost** | Official test: 82,332 flows | Threshold: 0.622933 (fixed using validation data)

| Metric | Baseline result | Research target | Status |
|---|---:|---:|---|
| Accuracy | 90.12% | ≥90% | Met |
| Precision | 86.51% | ≥90% | Not met |
| Attack recall | 97.21% | ≥95% | Met |
| F1 score | 91.55% | ≥90% | Met |
| ROC-AUC | 0.9846 | ≥0.95 | Met |
| False-positive rate | 18.57% | ≤5% | Not met |

The validation false-positive rate was 4.98%, but it increased to 18.57% on the official test set. Four of six technical goals were met. A stricter threshold reduced the official-test FPR to 4.02%, but recall fell to 90.93%. The original XGBoost remains the research baseline; neither setting is approved for production.

![Comparison of candidate model performance](reports/benchmark/04_model_comparison.png)

### What the project does

1. Profile network flow data, document data quality and assess partition overlap.
2. Clean and split training data, create network-domain features and evaluate feature selection and PCA.
3. Compare Logistic Regression, Random Forest, XGBoost and Isolation Forest (plus two feature-reduced logistic variants).
4. Explain model scores using SHAP, permutation importance and partial dependence. Audit operational group error rates and examine mitigation trade-offs.
5. Report results, limitations, ethical safeguards and a proposed controlled pilot.

## Repository structure

```text
CyberShield_AI/
├── README.md
├── requirements.txt
├── .gitignore
├── src/                        # Reproduction runner and verification checks
├── notebooks/                  # Steps 01–05 (completed Jupyter notebooks)
├── data/                       # Dataset instructions, raw files ignored
├── models/                     # Model instructions, serialized models ignored
├── reports/
│   ├── Final_Capstone_Report.md
│   ├── benchmark/              # Archived aggregate experimental outputs
│   ├── step02/                 # Data dictionary and locally generated EDA
│   ├── step04/                 # Training outputs generated locally
│   └── step05/                 # Explainability outputs generated locally
├── presentations/              # Technical and business PowerPoint decks
└── docs/                       # Dataset guide, model card, run guide and checklist
```

## Quick start

### 1. Create the environment

Python 3.12 is recommended for a common environment. Step 4 used Python 3.13.5; Step 5 used Python 3.12.16 with the same core ML-library versions. See [reproducibility guide](docs/REPRODUCIBILITY.md) for Windows/macOS/Linux setup and caveats.

```bash
python -m venv .venv
# Activate the environment (see guide), then:
python -m pip install -r requirements.txt
python -m ipykernel install --user --name cybershield-ai --display-name "Python (CyberShield AI)"
python -m pip check
```

### 2. Obtain the dataset

Download the two official partition files from [UNSW Research](https://research.unsw.edu.au/projects/unsw-nb15-dataset). Put them in `data/`: `UNSW_NB15_training-set.csv` and `UNSW_NB15_testing-set.csv`.

Raw dataset files are intentionally absent from the repository. Verify SHA-256:
```bash
python -m src.verify_project --stage inputs
```

### 3. Reproduce the study

Open Jupyter Notebook:
```bash
python -m notebook
```
Choose **Python (CyberShield AI)** and run the numbered notebooks from Step 1 to Step 5. Step 4 creates trained artifacts; Step 5 uses them.

| Step | Notebook prefix | Purpose |
|---|---|---|
| 1 | `01_` | Problem framing, objectives, KPIs |
| 2 | `02_` | Data understanding, dictionary, exploratory summaries |
| 3 | `03_` | Data preprocessing, EDA and feature engineering |
| 4 | `04_` | Model training, validation and benchmark comparisons |
| 5 | `05_` | Explainability, operational fairness and mitigation |

Optional headless execution (runs the same code; preserves original notebook files):
```bash
python -m src.reproduce --list
python -m src.reproduce --kernel cybershield-ai
python -m src.verify_project --stage results
```

Check required submission files and archived outputs:
```bash
python -m src.verify_project --stage submission
python -m src.verify_project --stage reference
```

## Responsible AI and research limitations

This is a controlled, historical benchmark with simulated attack behavior. The training data were deduplicated and filtered, and 8,541 test flows matched original training predictor patterns. The nonmatching test subset gave 96.72% recall and 18.10% FPR. The model heavily depends on source TTL; operational error rates differ by network protocol/service. These groups are not human demographic categories. Use contemporary authorized data, human review, drift monitoring and rollback before any pilot; do not auto-block.

![False-alert and missed-attack trade-off](reports/benchmark/07_alert_tradeoff.png)

## Deliverables

- [Final capstone report](reports/Final_Capstone_Report.md)
- [Archived aggregate metrics and figures](reports/benchmark/)
- [Model card](docs/MODEL_CARD.md)
- [Dataset and citations](docs/DATASET.md)
- [Reproducibility instructions](docs/REPRODUCIBILITY.md)
- [GitHub submission checklist](docs/SUBMISSION_CHECKLIST.md)
- [Presentation folder](presentations/)

## Attribution and AI disclosure

UNSW-NB15 is attributed to its dataset authors. Consult [the dataset guide and five requested references](docs/DATASET.md) for research-use terms and bibliography. This project does not redistribute the original CSVs or grant dataset rights. ChatGPT assisted in planning, coding, documentation, and presentation drafting; the numerical results are based on executed notebook outputs. The author should inspect and reproduce the work, add their own identity as required, and follow course disclosure requirements.

## Step 8 – Optional Deployment & MLOps

CyberShield AI includes a local Streamlit dashboard for network
traffic anomaly detection using the trained XGBoost model.

### Launch the application

Install the deployment dependencies:

```bash
python -m pip install -r requirements-deployment.txt
```

Run the application:

```bash
python -m streamlit run app.py --server.address 127.0.0.1
```

### Deployment resources

- [Deployment Guide](docs/DEPLOYMENT_GUIDE.md)
- [Deployment & MLOps Notebook](notebooks/08_Deployment_MLOps.ipynb)
- [Deployment & MLOps Report](reports/Deployment_MLOps_Report.md)

This application is an offline research prototype and does not
perform real-time network monitoring or automatic traffic blocking.

## Enhanced FastAPI Deployment and MLOps

Start the FastAPI backend:

    python -m uvicorn api:app --host 127.0.0.1 --port 8000

In a separate terminal, start the API-connected dashboard:

    python -m streamlit run app_api.py --server.address 127.0.0.1 --server.port 8502

- API documentation: http://127.0.0.1:8000/docs
- Dashboard: http://127.0.0.1:8502
- Experiment history: http://127.0.0.1:8000/v1/runs
- [FastAPI Deployment Guide](docs/FASTAPI_DEPLOYMENT_GUIDE.md)
- [MLOps Verification Report](reports/FastAPI_MLOps_Addendum.md)
