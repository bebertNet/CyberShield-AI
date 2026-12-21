# Dataset location (local only)

Place the two official UNSW-NB15 partition CSV files directly in this folder:

- UNSW_NB15_training-set.csv (175,341 rows)
- UNSW_NB15_testing-set.csv (82,332 rows)

The alternative location `data/raw/` is supported by the provided notebooks.
Download from the [official UNSW Research dataset page](https://research.unsw.edu.au/projects/unsw-nb15-dataset). Do not substitute the four much larger source CSV files, or a reshuffled or renamed third-party split. See [dataset guide and references](../docs/DATASET.md). Run `python -m src.verify_project --stage inputs` from the repository root to verify the reference SHA-256 hashes.

Raw CSVs are intentionally excluded from Git. Notebooks regenerate the processed data and model files locally; published aggregate research results live under reports. Review institutional and dataset usage conditions before redistributing derived artifacts.
