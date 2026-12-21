"""Configuration-driven batch inference service shared by FastAPI and CLI."""
from dataclasses import dataclass
import hashlib
import math
from pathlib import Path
from threading import Lock
from time import perf_counter
import tomllib

import numpy as np
import pandas as pd

from src.inference import (
    MODEL_REL, TEST_REL, MAX_BYTES, MAX_ROWS, RAW, load_model, read_batch,
    score_batch, evaluate, classify,
)
from src.monitoring import summarize
from src.experiment_tracking import RunTracker

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / "configs" / "deployment.toml"


class InputError(ValueError):
    """Invalid input: safe to report to a local authorized user."""


@dataclass(frozen=True)
class DeploymentConfig:
    name: str
    default_threshold: str | float
    allow_threshold_simulation: bool
    simulation_cutoffs: tuple[float, ...]
    max_rows: int
    max_upload_bytes: int
    enable_local_test: bool
    expected_model_sha256: str
    config_sha256: str


def _cutoff(value):
    if isinstance(value, bool):
        raise ValueError("Threshold must be a finite number in [0, 1].")
    try:
        t = float(value)
    except (ValueError, TypeError) as exc:
        raise ValueError("Threshold must be a finite number in [0, 1].") from exc
    if not math.isfinite(t) or not 0 <= t <= 1:
        raise ValueError("Threshold must be a finite number in [0, 1].")
    return t


def read_config(path=DEFAULT_CONFIG):
    raw = Path(path).read_bytes()
    d = tomllib.loads(raw.decode("utf-8"))["deployment"]
    expected_keys = {"name", "default_threshold", "allow_threshold_simulation",
                     "simulation_cutoffs", "max_rows", "max_upload_mib",
                     "enable_local_test", "expected_model_sha256"}
    if set(d) != expected_keys:
        raise ValueError("Unexpected or missing [deployment] keys.")
    if not isinstance(d["name"], str) or not d["name"].strip():
        raise ValueError("Deployment name is required.")
    if any(type(d[k]) is not bool for k in ("allow_threshold_simulation", "enable_local_test")):
        raise ValueError("Boolean options must be true or false.")
    if (type(d["max_rows"]) is not int or not 1 <= d["max_rows"] <= MAX_ROWS or
            type(d["max_upload_mib"]) is not int or not 1 <= d["max_upload_mib"] <= MAX_BYTES // 1048576):
        raise ValueError("Config may only reduce the safe row and upload limits.")
    if not isinstance(d["simulation_cutoffs"], list) or len(d["simulation_cutoffs"]) > 10:
        raise ValueError("Provide at most 10 simulation cutoffs.")
    default = d["default_threshold"]
    if default != "saved":
        default = _cutoff(default)
        if not d["allow_threshold_simulation"]:
            raise ValueError("A custom default needs threshold simulation enabled.")
    sha = d["expected_model_sha256"]
    if not isinstance(sha, str) or (sha and (len(sha) != 64 or any(c not in '0123456789abcdef' for c in sha.lower()))):
        raise ValueError("expected_model_sha256 must be empty or a 64-digit SHA-256.")
    return DeploymentConfig(
        d["name"], default, d["allow_threshold_simulation"],
        tuple(_cutoff(x) for x in d["simulation_cutoffs"]),
        d["max_rows"], d["max_upload_mib"] * 1048576,
        d["enable_local_test"], sha.lower(), hashlib.sha256(raw).hexdigest(),
    )


class DeploymentService:
    def __init__(self, root=ROOT, config_path=DEFAULT_CONFIG, loader=load_model):
        self.root = Path(root)
        self.config = read_config(config_path)
        if self.config.expected_model_sha256:
            digest = hashlib.sha256((self.root / MODEL_REL).read_bytes()).hexdigest()
            if digest != self.config.expected_model_sha256:
                raise RuntimeError("Model fingerprint differs from trusted configured fingerprint.")
        # Only the fixed local, trusted Step 4 artifact can be deserialized.
        self.bundle, self.meta = loader(self.root)
        if self.config.expected_model_sha256 and self.meta["artifact_sha256"] != self.config.expected_model_sha256:
            raise RuntimeError("Loaded artifact fingerprint mismatch.")
        self.tracker = RunTracker(self.root)
        self.lock = Lock()

    def model_info(self):
        return {**self.meta, "deployment": self.config.name,
                "config_sha256": self.config.config_sha256,
                "default_threshold": self.resolve_threshold(None),
                "simulation_cutoffs": list(self.config.simulation_cutoffs),
                "allow_threshold_simulation": self.config.allow_threshold_simulation,
                "local_test_enabled": self.config.enable_local_test,
                "local_test_available": (self.root / TEST_REL).is_file(),
                "max_rows": self.config.max_rows,
                "max_upload_bytes": self.config.max_upload_bytes,
                "tracked_runs": "Local SQLite aggregate ledger"}

    def resolve_threshold(self, threshold):
        choice = self.config.default_threshold if threshold is None else threshold
        if choice == "saved":
            return float(self.meta["threshold"])
        try:
            t = _cutoff(choice)
        except ValueError as exc:
            raise InputError(str(exc)) from exc
        if not self.config.allow_threshold_simulation and t != self.meta["threshold"]:
            raise InputError("Custom threshold simulation is disabled.")
        return t

    def local_data(self):
        if not self.config.enable_local_test:
            raise InputError("Local test data endpoint disabled.")
        path = self.root / TEST_REL
        if not path.is_file():
            raise FileNotFoundError("Place the authorized official test dataset in data/.")
        if path.stat().st_size > self.config.max_upload_bytes:
            raise InputError("Local test CSV exceeds configured size limit.")
        return path.read_bytes()

    def run(self, data, threshold=None, source="uploaded_csv"):
        if source not in {"local_test", "uploaded_csv"}:
            raise InputError("Invalid source.")
        t = self.resolve_threshold(threshold)
        if not data or len(data) > self.config.max_upload_bytes:
            raise InputError("CSV is empty or exceeds configured byte limit.")
        try:
            frame = read_batch(data)
            if len(frame) > self.config.max_rows:
                raise InputError("CSV exceeds configured row limit.")
            with self.lock:
                start = perf_counter()
                scores, quality = score_batch(frame, self.bundle)
                elapsed = perf_counter() - start
            ev = evaluate(frame, scores, t)
        except (ValueError, UnicodeError, pd.errors.ParserError) as exc:
            raise InputError(str(exc)) from exc
        agg = summarize(scores, t, quality, self.meta, ev, elapsed)
        agg.update({"source": source, "config_sha256": self.config.config_sha256,
                    "threshold_mode": "saved_validation" if t == self.meta["threshold"] else "simulation"})
        cutoffs = {float(self.meta["threshold"]), t}
        if self.config.allow_threshold_simulation:
            cutoffs.update(self.config.simulation_cutoffs)
        comparisons = []
        for ct in sorted(cutoffs):
            pred = classify(scores, ct)
            e = evaluate(frame, scores, ct)
            comparisons.append({"threshold": ct, "alerts": int(pred.sum()),
                                "alert_rate": float(pred.mean()),
                                "recall": e.get("recall") if e and e.get("valid") else None,
                                "fpr": e.get("fpr") if e and e.get("valid") else None})
        hits, edges = np.histogram(scores, bins=np.linspace(0, 1, 11))
        histogram = [{"score_band": f"{a:.1f}–{b:.1f}", "flows": int(n)}
                     for a, b, n in zip(edges[:-1], edges[1:], hits)]
        entry = self.tracker.record(agg)
        return {"run": entry, "score_histogram": histogram,
                "cutoff_comparison": comparisons, "raw_feature_count": len(RAW)}
