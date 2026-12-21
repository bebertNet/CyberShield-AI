"""Capture exact observed core ML versions for optional container builds."""
from importlib.metadata import version
from pathlib import Path

from src.deployment import ROOT


def main():
    packages = ["numpy", "pandas", "scipy", "scikit-learn", "joblib", "xgboost", "threadpoolctl"]
    path = ROOT / "runs" / "requirements-runtime-local.txt"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(f"{p}=={version(p)}\n" for p in packages), encoding="utf-8")
    print("Captured:", path)
    print(path.read_text())
    print("Optional: docker build --build-arg CORE_REQUIREMENTS=runs/requirements-runtime-local.txt -t cybershield-api .")
    print("Exact version pins are not a cross-platform lock and do not prove container compatibility.")


if __name__ == "__main__":
    main()
