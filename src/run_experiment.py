"""Config-driven local experiment; shares the API's service and ledger."""
import argparse
import json
from pathlib import Path

from src.deployment import ROOT, DEFAULT_CONFIG, DeploymentService


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--threshold", default=None, help="saved or a simulation cutoff (e.g. 0.90)")
    parser.add_argument("--csv", type=Path, help="Optional authorized local CSV; otherwise use official test CSV")
    args = parser.parse_args()
    svc = DeploymentService(ROOT, args.config)
    if args.csv:
        if args.csv.stat().st_size > svc.config.max_upload_bytes:
            parser.error("CSV exceeds configured limit.")
        data = args.csv.read_bytes()
        source = "uploaded_csv"
    else:
        data, source = svc.local_data(), "local_test"
    result = svc.run(data, args.threshold, source)
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
