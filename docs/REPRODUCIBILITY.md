# Reproducibility guide

Use a fresh Python 3.12 environment, preferably Python 3.12.16 if available. The original Step 4 recorded Python 3.13.5, whereas Step 5 recorded Python 3.12.16. Both recorded the same core ML-library versions. The requirements file pins those core versions and the reference plotting library versions; Jupyter tools have compatible version ranges rather than an exact dependency lock. A different operating system, Python patch version, or hardware may result in small numerical differences.

From the project root in a terminal:

**Windows PowerShell**
```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m ipykernel install --user --name cybershield-ai --display-name "Python (CyberShield AI)"
python -m pip check
```

**macOS / Linux**
```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m ipykernel install --user --name cybershield-ai --display-name "Python (CyberShield AI)"
python -m pip check
```

Place the two unmodified official UNSW-NB15 files in `data/`. Verify integrity:
```bash
python -m src.verify_project --stage inputs
python -m src.reproduce --list
```

Open Jupyter with `python -m notebook`, select the installed **Python (CyberShield AI)** kernel, then select Restart and Run All for each notebook in order. Alternatively, run the same notebooks headlessly:
```bash
python -m src.reproduce --kernel cybershield-ai
python -m src.verify_project --stage results
```

The runner saves executed copies to `reports/local_executed/` and does not edit the original notebooks. The notebooks themselves regenerate their usual model and report outputs in the project root; back up any prior outputs before a rerun. Step 5 depends on Step 4's model bundle, training configuration, prediction file and split manifest, so Step 4 must complete first.

If the independent results differ beyond the documented tolerance, inspect dataset hashes, library versions, notebook contents and split seed. Do not overwrite archived reference results to force a pass. Record changes openly. Capturing `python -m pip freeze > environment-lock.txt` after a successful local rerun is optional; inspect the generated file before committing.

The verification script checks required local files, dataset identity and metric consistency. It cannot determine whether unseen flow attributes were leaked, confirm GitHub visibility, or independently establish model generalization. The complete fresh-environment run is the submitter's final verification. Do not publish raw CSVs, per-flow records, credentials or binary model files. See [submission checklist](SUBMISSION_CHECKLIST.md).
