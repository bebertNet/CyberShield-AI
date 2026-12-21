"""Offline inference using the trusted Step 4 XGBoost artifact; no model fitting."""
from __future__ import annotations

import csv
import hashlib
import io
from pathlib import Path
import platform
from importlib.metadata import version, PackageNotFoundError

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score, roc_auc_score,
    average_precision_score, confusion_matrix,
)

MODEL_REL = Path("models/step04/best_model.joblib")
TEST_REL = Path("data/UNSW_NB15_testing-set.csv")
MAX_ROWS = 100_000
MAX_BYTES = 64 * 1024 * 1024
CATS = ("proto", "service", "state")
RAW = tuple("""dur proto service state spkts dpkts sbytes dbytes rate sttl dttl sload dload
sloss dloss sinpkt dinpkt sjit djit swin stcpb dtcpb dwin tcprtt synack ackdat
smean dmean trans_depth response_body_len ct_srv_src ct_state_ttl ct_dst_ltm
ct_src_dport_ltm ct_dst_sport_ltm ct_dst_src_ltm is_ftp_login ct_ftp_cmd
ct_flw_http_mthd ct_src_ltm ct_srv_dst is_sm_ips_ports""".split())


def package_versions():
    out = {"python": platform.python_version()}
    for name in ["numpy", "pandas", "scikit-learn", "xgboost", "joblib", "streamlit", "protobuf"]:
        try:
            out[name] = version(name)
        except PackageNotFoundError:
            out[name] = "not installed"
    return out


def load_model(root: Path):
    """Only load the fixed, trusted local artifact produced in Step 4."""
    path = Path(root) / MODEL_REL
    if not path.is_file():
        raise FileNotFoundError(f"Missing {MODEL_REL}. Run notebook 04 in Jupyter first.")
    # Hash identifies the artifact; it is NOT a trust or authenticity check.
    data = path.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    bundle = joblib.load(io.BytesIO(data))
    required = {"model", "preprocessor", "transform", "threshold", "kind", "raw_features"}
    if not isinstance(bundle, dict) or not required.issubset(bundle):
        raise ValueError("Not a Step 4 model bundle.")
    if (bundle["kind"] != "classifier" or bundle["transform"] is not None
            or type(bundle["model"]).__name__ != "XGBClassifier"):
        raise ValueError("The demo expects the Step 4 XGBoost winning model, not another model.")
    if tuple(bundle["raw_features"]) != RAW:
        raise ValueError("The artifact input schema differs from the 42-feature Step 4 schema.")
    if list(bundle["model"].classes_) != [0, 1]:
        raise ValueError("Expected class order [0, 1].")
    threshold = float(bundle["threshold"])
    if not np.isfinite(threshold) or not 0 <= threshold <= 1:
        raise ValueError("Invalid threshold in saved artifact.")
    return bundle, {"model": "XGBoost", "artifact_sha256": digest,
                    "threshold": threshold, "raw_feature_count": len(RAW),
                    "versions": package_versions()}


def read_batch(data: bytes) -> pd.DataFrame:
    """Reject malformed headers, oversized or empty uploads; preserve every flow."""
    if not data or len(data) > MAX_BYTES:
        raise ValueError("CSV must be nonempty and no larger than 64 MiB.")
    decoded = data.decode("utf-8-sig")
    try:
        header = next(csv.reader(io.StringIO(decoded)))
    except StopIteration:
        raise ValueError("CSV has no header.") from None
    if len(header) != len(set(header)):
        raise ValueError("Duplicate CSV column names are not allowed.")
    if any(not x.strip() for x in header):
        raise ValueError("Blank CSV column names are not allowed.")
    # Force categorical columns to object strings, including codes that look numeric.
    frame = pd.read_csv(io.StringIO(decoded), nrows=MAX_ROWS + 1,
                        dtype={c: "object" for c in CATS if c in header})
    if not isinstance(frame.index, pd.RangeIndex):
        raise ValueError("CSV has inconsistent field counts; inspect its records and header.")
    if not 1 <= len(frame) <= MAX_ROWS:
        raise ValueError(f"CSV must contain 1–{MAX_ROWS:,} records.")
    return frame


def engineer(raw: pd.DataFrame) -> pd.DataFrame:
    """Identical seven engineered features to notebook 04."""
    d = raw.copy().replace([np.inf, -np.inf], np.nan)
    d["total_bytes"] = d.sbytes + d.dbytes
    d["total_packets"] = d.spkts + d.dpkts
    d["avg_packet_bytes"] = d.total_bytes / d.total_packets.clip(lower=1)
    d["source_byte_share"] = d.sbytes / d.total_bytes.clip(lower=1)
    d["loss_ratio"] = (d.sloss + d.dloss) / d.total_packets.clip(lower=1)
    d["total_load"] = d.sload + d.dload
    d["duration_band"] = pd.cut(d.dur, [-np.inf, .001, 1, np.inf],
                                labels=["very_short", "short", "long"]).astype(object)
    return d


def prepare(frame: pd.DataFrame, bundle: dict):
    if not 1 <= len(frame) <= MAX_ROWS:
        raise ValueError(f"Expected 1–{MAX_ROWS:,} records.")
    if frame.columns.duplicated().any():
        raise ValueError("Duplicate column names.")
    missing = [c for c in RAW if c not in frame]
    if missing:
        raise ValueError("Missing required features: " + ", ".join(missing))
    extra = [str(c) for c in frame.columns if c not in RAW]
    if len(extra) > 100:
        raise ValueError("Too many extra columns; use the UNSW-NB15 feature schema.")
    d = frame.loc[:, list(RAW)].copy()
    for c in RAW:
        if c in CATS:
            d[c] = d[c].map(lambda x: str(x) if pd.notna(x) else np.nan).astype(object)
            continue
        vals = pd.to_numeric(d[c], errors="coerce")
        if (d[c].notna() & vals.isna()).any():
            raise ValueError(f"Non-numeric entries in {c}; correct the source CSV.")
        vals = vals.astype(float).replace([np.inf, -np.inf], np.nan)
        if (vals < 0).any():
            raise ValueError(f"Negative values in {c}; Step 4 requires nonnegative features.")
        d[c] = vals
    null_cells = int(d.isna().sum().sum())
    unknown = {}
    fitted = bundle["preprocessor"]
    catpipe = fitted.named_transformers_["cat"]
    encoder = catpipe.named_steps["onehot"]
    for c, known in zip(fitted.transformers_[1][2], encoder.categories_):
        if c in CATS:
            unknown[c] = int((d[c].notna() & ~d[c].isin(known)).sum())
    engineered = engineer(d)
    if np.isinf(engineered.select_dtypes(include="number").to_numpy()).any():
        raise ValueError("Derived features overflowed; inspect extreme input values.")
    quality = {"rows": len(frame), "raw_feature_count": len(RAW),
               "missing_or_nonfinite_cells": null_cells,
               "rows_with_missing_features": int(d.isna().any(axis=1).sum()),
               "unknown_category_cells": unknown,
               "ignored_column_count": len(extra),
               "duplicate_predictor_rows": int(d.duplicated().sum())}
    return engineered, quality


def score_batch(frame, bundle):
    engineered, quality = prepare(frame, bundle)
    features = bundle["preprocessor"].transform(engineered)
    array = features.data if hasattr(features, "tocsr") else np.asarray(features)
    if not np.isfinite(array).all():
        raise ValueError("Preprocessed feature matrix contains non-finite values.")
    score = np.asarray(bundle["model"].predict_proba(features)[:, 1], dtype=float)
    if score.shape != (len(frame),) or not np.isfinite(score).all() or ((score < 0) | (score > 1)).any():
        raise ValueError("Model returned invalid scores.")
    return score, quality


def classify(scores, threshold):
    t = float(threshold)
    if not np.isfinite(t) or not 0 <= t <= 1:
        raise ValueError("Threshold must be between 0 and 1.")
    return (np.asarray(scores) >= t).astype(int)


def evaluate(frame, scores, threshold):
    """Use labels for retrospective evaluation only, never as input."""
    if "label" not in frame:
        return None
    labels = pd.to_numeric(frame["label"], errors="coerce")
    if labels.isna().any() or not labels.isin([0, 1]).all():
        return {"valid": False, "reason": "Labels must all be binary 0/1."}
    y = labels.to_numpy(dtype=int)
    pred = classify(scores, threshold)
    tn, fp, fn, tp = map(int, confusion_matrix(y, pred, labels=[0, 1]).ravel())
    both = len(np.unique(y)) == 2
    return {"valid": True, "accuracy": float(accuracy_score(y, pred)),
            "precision": float(precision_score(y, pred, zero_division=0)) if tp+fp else None,
            "recall": float(recall_score(y, pred, zero_division=0)) if tp+fn else None,
            "f1": float(f1_score(y, pred, zero_division=0)) if 2*tp+fp+fn else None,
            "fpr": fp/(tn+fp) if tn+fp else None,
            "roc_auc": float(roc_auc_score(y, scores)) if both else None,
            "average_precision": float(average_precision_score(y, scores)) if both else None,
            "tn": tn, "fp": fp, "fn": fn, "tp": tp}
