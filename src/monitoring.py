"""Aggregate-only batch monitoring; no persistence, network capture or automated action."""
from datetime import datetime, timezone
import numpy as np

from src.inference import classify


def summarize(scores, threshold, quality, metadata, evaluation, seconds):
    pred = classify(scores, threshold)
    n = int(len(pred))
    alerts = int(pred.sum())
    return {"generated_utc": datetime.now(timezone.utc).isoformat(),
            "mode": "offline batch; human review only",
            "model": metadata["model"], "artifact_sha256": metadata["artifact_sha256"],
            "versions": metadata["versions"], "saved_threshold": metadata["threshold"],
            "applied_threshold": float(threshold),
            "records": n, "predicted_anomalous": alerts, "predicted_normal": n-alerts,
            "alert_rate": alerts/n, "mean_score": float(np.mean(scores)),
            "p95_score": float(np.quantile(scores, .95)),
            "inference_seconds": float(seconds), "input_quality": quality,
            "evaluation": evaluation,
            "limitations": "Alert rate and quality counters are screening indicators, not confirmed attacks, drift tests or live monitoring."}
