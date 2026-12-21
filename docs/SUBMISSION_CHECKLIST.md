# Step 7 — GitHub profile and submission (15 points)

## Merge the Step 7 overlay

1. Back up your existing CyberShield_AI directory.
2. Extract this package into the existing project root. Merge folders; review the new README, requirements and .gitignore against existing versions before replacing them.
3. Keep your five completed notebooks, Step 2 data dictionary, saved reports and both Step 6 presentations. Do not replace your completed original work with blank templates. Add your correct name/course to the report if required.
4. Confirm the root has `src/`, `notebooks/`, `data/`, `models/`, `reports/`, `presentations/`, `docs/`, README, requirements and .gitignore.
5. Run `python -m src.verify_project --stage submission`, `--stage inputs`, then after reruns `--stage results`.

## Profile and repository
- [ ] Use your own GitHub account and an appropriate professional display name and bio (no sensitive employer details).
- [ ] Create a repository named `CyberShield-AI`. Keep it private while reviewing; change visibility to **Public** only after reviewing everything, because the rubric requires public access.
- [ ] If pushing an existing local project, leave GitHub's optional README, license and gitignore initialization unchecked. This project already has those documentation/configuration files except a license; do not grant rights to third-party data.
- [ ] If you want an open-source license, confirm ownership and institutional permission before licensing your own code; dataset terms remain separate.
- [ ] The root README renders correctly, all internal links open, and the final report is present.
- [ ] Requirements are pinned for the core libraries; reproduction instructions, source, model card, dataset guide and references are present.
- [ ] Completed notebooks and two slide decks are included and personally reviewed.
- [ ] The 45-variable data dictionary and aggregate evaluation tables/figures are included.
- [ ] Review notebook outputs and history for individual traffic records, credentials, or personal information. Clear notebook outputs before public push if needed.
- [ ] Raw data, per-flow prediction files, split manifests, binary models, local environment, and private artifacts are excluded. Verify stage contents; .gitignore does not untrack already-tracked files.
- [ ] Test cloning/fetching from the public repo with no sign-in after publication.
- [ ] Create honest, descriptive commits as work is added. Do not backdate or manufacture a development history. Never force push an existing repo.
- [ ] Copy the actual repository URL into your submission portal.

## Suggested staged commit sequence

Run from the existing project root. For a new Git project:
```bash
git init -b main
git add README.md requirements.txt .gitignore docs/ data/README.md models/README.md
git status --short
git diff --cached --stat
git commit -m "docs: document project, dataset and reproducibility"

git add src/ notebooks/
git status --short
git diff --cached --stat
git commit -m "feat: add capstone notebooks and reproducibility utilities"

git add reports/Final_Capstone_Report.md reports/benchmark/
# Also stage your reviewed data dictionary (choose its actual path):
git add reports/step02/data_dictionary.csv
git status --short
git diff --cached --stat
git commit -m "docs: add final report and aggregate benchmark findings"

git add presentations/
git status --short
git diff --cached --stat
git commit -m "docs: add technical and business presentations"
```
Before each commit, inspect `git diff --cached` where practical. Add only reviewed aggregate earlier reports if needed, never row-level files. For an existing repository, skip `git init`, preserve its history, and check `git remote -v` before modifying the remote.

Once the new repository is ready, copy its HTTPS URL from GitHub and execute (replace YOUR_USERNAME):
```bash
git remote add origin https://github.com/YOUR_USERNAME/CyberShield-AI.git
git remote -v
git push -u origin main
```
Sign in using the Git credential manager, token flow or GitHub CLI authentication as applicable; never paste credentials into files or commit messages. If origin already exists, confirm its intended URL; do not add it again blindly. Verify `git log --oneline`, the GitHub default branch, and visibility. Official guide: https://docs.github.com/en/migrations/importing-source-code/using-the-command-line-to-import-source-code/adding-locally-hosted-code-to-github

**Status:** The rubric's GitHub deliverable is complete only after you have pushed a reviewed public repository and submitted its actual URL. The package prepares files and instructions; it does not create or publish your account/repository.
