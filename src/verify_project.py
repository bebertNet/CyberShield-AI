"""Validate repository structure and dataset bytes; check saved metrics against counts.

Usage from the repository root:
  python -m src.verify_project --stage submission
  python -m src.verify_project --stage inputs
  python -m src.verify_project --stage results
"""
from __future__ import annotations
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILES = {
    "UNSW_NB15_training-set.csv": "bec7dd5ec88dc2a0ccc7a07879d338395ed7421750f675fd0339e07dfe0648fa",
    "UNSW_NB15_testing-set.csv": "734fe6642edf758f7c94d7d9149426b49d202fe8e7bf0bef47392489c3c0a559",
}
def find_notebook(root: Path, step: int) -> Path:
    matches = sorted((root / "notebooks").glob(f"{step:02d}*.ipynb"))
    if len(matches) != 1:
        raise ValueError(f"Step {step}: expected one notebook with prefix {step:02d}; found {len(matches)}.")
    return matches[0]

def data_folder(root: Path) -> Path:
    for path in (root / "data", root / "data" / "raw"):
        if all((path / name).is_file() for name in FILES): return path
    raise FileNotFoundError("Both official CSVs must be together in data/ or data/raw/.")

def sha256(path: Path) -> str:
    with path.open("rb") as f:
        h=hashlib.sha256()
        for block in iter(lambda: f.read(1024*1024), b""): h.update(block)
    return h.hexdigest()

def read_rows(path: Path) -> list[dict[str,str]]:
    with path.open(encoding="utf-8-sig", newline="") as f: return list(csv.DictReader(f))

def check_metrics(path: Path) -> int:
    rows = read_rows(path)
    if not rows: raise ValueError(f"No data in {path}.")
    for r in rows:
        tn,fp,fn,tp = (int(r[k]) for k in ("tn","fp","fn","tp"))
        n=tn+fp+fn+tp
        div=lambda a,b:a/b if b else 0
        precision,recall=div(tp,tp+fp),div(tp,tp+fn)
        expected={"accuracy":div(tp+tn,n),"precision":precision,"recall":recall,
                  "f1":div(2*precision*recall,precision+recall),"fpr":div(fp,fp+tn)}
        for k,v in expected.items():
            if not math.isclose(float(r[k]),v,rel_tol=0,abs_tol=1e-7):
                raise ValueError(f"{path.name}: metric {k} inconsistent with confusion counts: {r}")
        if "n" in r and int(r["n"])!=n: raise ValueError(f"{path.name}: n is inconsistent.")
    return len(rows)

def check_reference(root: Path) -> None:
    p=root/"reports"/"benchmark"
    for name in ("model_metrics.csv","mitigation_metrics.csv"):
        print(f"PASS {name}: {check_metrics(p/name)} metric rows consistent")
    row=next(r for r in read_rows(p/"model_metrics.csv") if r["model"]=="xgboost" and r["split"]=="official_test")
    if tuple(int(row[k]) for k in ("tn","fp","fn","tp"))!=(30130,6870,1266,44066):
        raise ValueError("Reference confusion matrix differs from archived Step 4 result.")
    print("PASS original official-test XGBoost confusion matrix")

METRICS=("accuracy","precision","recall","f1","roc_auc","average_precision","fpr")
RESULT_FILES=(("step04","model_metrics.csv","model"),("step05","mitigation_metrics.csv","experiment"))
ORIGINAL_TOLERANCE=0.0005
COUNTS=("tn","fp","fn","tp")

def review_rerun(root: Path, strict: bool = False) -> None:
    check_reference(root)
    comparisons=0
    outside=0
    locals_by_step={}
    for step,name,key in RESULT_FILES:
        path=root/"reports"/step/name
        print(f"PASS local {step}/{name}: {check_metrics(path)} metric rows internally consistent")
        ref=read_rows(root/"reports"/"benchmark"/name)
        local=read_rows(path)
        expected={(r[key],r["split"]):r for r in ref}
        got={(r[key],r["split"]):r for r in local}
        if len(expected)!=len(ref) or len(got)!=len(local) or expected.keys()!=got.keys():
            raise ValueError(f"{step}: duplicate or missing model/experiment-split rows")
        locals_by_step[step]=got
        split_diffs=[]
        for identity,old in expected.items():
            new=got[identity]
            old_counts=[int(old[k]) for k in COUNTS]
            new_counts=[int(new[k]) for k in COUNTS]
            if min(new_counts)<0 or (old_counts[0]+old_counts[1],old_counts[2]+old_counts[3])!=(new_counts[0]+new_counts[1],new_counts[2]+new_counts[3]):
                raise ValueError(f"{step} {identity}: label denominators differ from reference or counts are negative")
            for metric in METRICS:
                old_value=float(old[metric])
                new_value=float(new[metric])
                if not (math.isfinite(new_value) and 0<=new_value<=1):
                    raise ValueError(f"{step} {identity}: invalid {metric}")
                delta=abs(old_value-new_value)
                comparisons+=1
                if delta>ORIGINAL_TOLERANCE:
                    split_diffs.append((delta,identity,metric,old_value,new_value))
            if not math.isfinite(float(new["threshold"])):
                raise ValueError(f"{step} {identity}: non-finite threshold")
        for model in {k[0] for k in got}:
            ts=[float(r["threshold"]) for i,r in got.items() if i[0]==model]
            if any(not math.isclose(ts[0],t,rel_tol=0,abs_tol=1e-12) for t in ts):
                raise ValueError(f"{step} {model}: threshold changed across partitions")
        outside+=len(split_diffs)
        if split_diffs:
            worst=max(split_diffs)
            print(f"REVIEW {step}: {len(split_diffs)} metric cells exceed the original {ORIGINAL_TOLERANCE} absolute tolerance. "
                  f"Largest difference: {worst[1]} {worst[2]} {worst[0]:.6f}.")
            for delta,identity,metric,old_value,new_value in sorted(split_diffs,reverse=True):
                print(f"  {identity[0]:20s} {identity[1]:14s} {metric:18s} reference={old_value:.6f} local={new_value:.6f} abs_diff={delta:.6f}")
        else:
            print(f"PASS {step}: all metric cells within original strict tolerance")
    m=locals_by_step["step04"]
    g=locals_by_step["step05"]
    eligible=[(identity[0],r) for identity,r in m.items()
              if identity[1]=="validation" and float(r["fpr"])<=0.05]
    if not eligible:
        raise ValueError("No model satisfies the predefined validation FPR constraint")
    winner=max(eligible,key=lambda item:(float(item[1]["recall"]),float(item[1]["average_precision"])))
    print(f"Validation-first winner: {winner[0]} (recall={float(winner[1]['recall']):.4%}, FPR={float(winner[1]['fpr']):.4%})")
    for part in ("validation","official_test","unseen_test"):
        left=m[("xgboost",part)]; right=g[("baseline",part)]
        for key in METRICS+("threshold",)+COUNTS:
            if not math.isclose(float(left[key]),float(right[key]),rel_tol=0,abs_tol=1e-12):
                raise ValueError(f"Step 4 XGBoost vs Step 5 baseline mismatch: {part} {key}")
    print("PASS Step 5 baseline matches local Step 4 XGBoost in all three partitions")
    base=g[("baseline","official_test")]
    alt=g[("stricter_threshold","official_test")]
    abl=g[("ttl_ablation","official_test")]
    goals={"accuracy":0.90,"precision":0.90,"recall":0.95,"f1":0.90,"roc_auc":0.95,"fpr":0.05}
    targets={k:(float(base[k])<=v if k=="fpr" else float(base[k])>=v) for k,v in goals.items()}
    ref_goals={"accuracy":True,"precision":False,"recall":True,"f1":True,"roc_auc":True,"fpr":False}
    if winner[0]!="xgboost" or targets!=ref_goals:
        raise ValueError("Core benchmark findings changed; revise report and model selection before claiming reproducibility")
    if float(g[("stricter_threshold","validation")]["fpr"])>0.01 or float(g[("ttl_ablation","validation")]["fpr"])>0.05:
        raise ValueError("Mitigation thresholds exceed their prespecified validation FPR caps")
    if not (float(alt["threshold"])>float(base["threshold"]) and
            float(alt["fpr"])<float(base["fpr"]) and float(alt["recall"])<float(base["recall"]) and
            float(abl["fpr"])>=float(base["fpr"])):
        raise ValueError("The original official-test mitigation trade-offs changed; review before claiming qualitative agreement")
    print("PASS core benchmark findings: same winner, same 4/6 target status, same mitigation trade-offs")
    if outside:
        print(f"STRICT NUMERICAL REPLICATION: NOT MET ({outside}/{comparisons} metric cells outside tolerance)")
        print("RESULT: saved outputs are internally consistent and key conclusions reproduce; numerical differences require disclosure.")
        print("This does not establish identical model artifacts or prove independent generalization.")
        if strict:
            raise ValueError("Strict numerical replication not met. See the differences above; do not alter archived references.")
    else:
        print("STRICT NUMERICAL REPLICATION: MET within existing tolerance (not bit-for-bit model identity)")
    print("PASS qualitative reproducibility checks (saved outputs only).")

def verify(root: Path, stage: str, strict: bool = False) -> None:
    if stage=="submission":
        expected=["README.md","requirements.txt",".gitignore","src/reproduce.py","reports/Final_Capstone_Report.md",
                  "reports/benchmark/model_metrics.csv","reports/benchmark/mitigation_metrics.csv",
                  "data/README.md","models/README.md","presentations/06_Technical_Presentation.pptx",
                  "presentations/06_Business_Presentation.pptx"]
        missing=[p for p in expected if not (root/p).is_file()]
        for i in range(1,6):
            try: notebook=find_notebook(root,i); json.loads(notebook.read_text(encoding="utf-8"))
            except (ValueError,OSError) as e: missing.append(str(e))
        if not ((root/"reports"/"step02"/"data_dictionary.csv").is_file() or (root/"reports"/"data_dictionary.csv").is_file()):
            missing.append("reports/step02/data_dictionary.csv (or reports/data_dictionary.csv)")
        if missing: raise FileNotFoundError("Missing/invalid submission deliverables:\n  - "+"\n  - ".join(missing))
        check_reference(root)
        print("PASS submission structure. Review licenses, notebook contents, Git staging and repository visibility manually.")
    elif stage=="inputs":
        folder=data_folder(root)
        for file,expected in FILES.items():
            actual=sha256(folder/file)
            if actual!=expected: raise ValueError(f"{file}: SHA-256 mismatch; restore exact official CSV.\nExpected {expected}\nGot {actual}")
            print(f"PASS {file}: reference SHA-256")
    elif stage=="results":
        review_rerun(root,strict=strict)
    elif stage=="reference":
        check_reference(root)

def main() -> int:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage",choices=("submission","inputs","results","reference"),default="submission")
    parser.add_argument("--root",type=Path,default=ROOT,help="Project root (default: repository containing this script)")
    parser.add_argument("--strict",action="store_true",help="Fail results stage if any metric cell exceeds the original 0.0005 absolute tolerance; default reports the difference explicitly while checking consistency and conclusions.")
    args=parser.parse_args()
    try: verify(args.root.resolve(),args.stage,strict=args.strict)
    except (ValueError,OSError,KeyError,StopIteration) as e:
        print(f"FAIL: {e}"); return 1
    return 0

if __name__=="__main__": raise SystemExit(main())
