"""Append-only JSONL audit trail.

Every tool call, decision, fetched source and result is written as one
JSON object per line to runs/<timestamp>/trace.jsonl. The file is only
ever opened in append mode - lines are never rewritten or deleted, so a
judge (or the user) can replay exactly what the agent saw and did.
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


class AuditLog:
    def __init__(self, run_dir: str):
        self.run_dir = run_dir
        os.makedirs(run_dir, exist_ok=True)
        self.path = os.path.join(run_dir, "trace.jsonl")
        # Append-only: create if missing, never truncate.
        self._fh = open(self.path, "a", encoding="utf-8")
        self.count = 0

    def log(self, event: str, **fields) -> dict:
        rec = {"ts": _now_iso(), "event": event}
        rec.update(fields)
        self._fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
        self._fh.flush()
        self.count += 1
        return rec

    def close(self):
        try:
            self._fh.close()
        except Exception:
            pass


def read_trace(path: str):
    """Yield parsed records from a trace.jsonl file (used by tests/tools)."""
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                yield json.loads(line)
