"""Local SQLite experiment ledger: aggregate metadata and metrics only."""
from pathlib import Path
from contextlib import closing
import json
import sqlite3
from uuid import uuid4


class RunTracker:
    def __init__(self, root):
        self.path = Path(root) / "runs" / "deployment_runs.sqlite3"
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.path, timeout=15)) as db, db:
            db.execute(
                """CREATE TABLE IF NOT EXISTS runs (
                run_id TEXT PRIMARY KEY,
                generated_utc TEXT NOT NULL,
                summary_json TEXT NOT NULL
                )"""
            )

    def record(self, summary):
        run_id = uuid4().hex
        entry = {"run_id": run_id, **summary}
        # No input rows, filenames, scores, labels, secrets or data hashes are added.
        payload = json.dumps(entry, allow_nan=False, sort_keys=True)
        with closing(sqlite3.connect(self.path, timeout=15)) as db, db:
            db.execute("INSERT INTO runs VALUES (?, ?, ?)",
                       (run_id, entry["generated_utc"], payload))
        return entry

    def recent(self, limit=20):
        if not 1 <= limit <= 100:
            raise ValueError("History limit must be between 1 and 100.")
        with closing(sqlite3.connect(self.path, timeout=15)) as db, db:
            result = db.execute(
                "SELECT summary_json FROM runs ORDER BY generated_utc DESC, run_id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [json.loads(r[0]) for r in result]
