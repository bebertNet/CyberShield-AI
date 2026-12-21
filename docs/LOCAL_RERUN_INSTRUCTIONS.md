# Apply the Step 7 local reproduction update

1. Back up your existing project, then extract the update into the existing CyberShield_AI project root; merge folders.
2. Replace only `src/verify_project.py` (the update intentionally changes its interpretation of results). The other files are newly added documentation and aggregate snapshots. Keep the original `reports/benchmark/` files and your actual Step 4/5 run outputs unchanged. Do not replace them with the local reproduction snapshots.
3. Run:
   ```bash
   python -m src.verify_project --stage inputs
   python -m src.verify_project --stage submission
   python -m src.verify_project --stage results
   ```
   The results command reports every comparison outside the original tolerance, verifies the saved CSV arithmetic and consistency, then tests model choice, target statuses and mitigation directions. For the uploaded local files it reports qualified qualitative agreement and explicitly says the strict numerical criterion was not met. To require strict numerical agreement and a nonzero exit status otherwise:
   ```bash
   python -m src.verify_project --stage results --strict
   ```
4. Add this paragraph to the main `README.md` and to `reports/Final_Capstone_Report.md` (preserve any personal changes):
   > Results shown in the primary report and Step 6 decks are from the archived reference run. A subsequent local rerun preserved the principal conclusions but exceeded the original numerical tolerance on some metric comparisons. The [local reproduction report](reports/Local_Reproduction_Report.md) documents the differences, both aggregate result sets, and the limitations of the comparison.
   For the final report inside `reports/`, change the link target from `reports/Local_Reproduction_Report.md` to `Local_Reproduction_Report.md`. Place the paragraph where a reader first encounters the benchmark results.
5. Retain previously executed notebooks, Step 6 slides and original final report as reference-run evidence. Label the numbers **Archived reference run** in presentation speaker notes or subtitle. If you prefer to report local figures instead, revise all linked metrics/figures, including the local Step 5 group, SHAP and other audit outputs (not provided in the two CSVs). Do not mix reference and local values within one run.
6. Record local environment and verify dataset hashes:
   ```bash
   python --version
   python -m pip show numpy pandas scikit-learn xgboost shap joblib
   python -m pip check
   ```
   The two uploaded CSVs alone do not establish the cause of the numerical difference.
7. Review and commit the reproducibility addendum and utility:
   ```bash
   git add src/verify_project.py docs/LOCAL_RERUN_INSTRUCTIONS.md reports/Local_Reproduction_Report.md reports/local_reproduction/ README.md reports/Final_Capstone_Report.md
   git diff --cached --stat
   git commit -m "docs: disclose local reproduction differences and verification"
   ```
   If you already published the repository, push after reviewing the staged files. Otherwise continue with the original Step 7 Git instructions. Do not publish raw datasets, row-level predictions or credentials.
