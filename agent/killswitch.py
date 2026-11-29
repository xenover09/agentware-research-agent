"""Kill switch + run budgets.

Three independent stop mechanisms, checked before every tool call and
during every wait:

1. STOP file - if a file named ``STOP`` exists in the run folder (or in
   the current working directory, or at an explicit --stop-file path),
   the agent halts mid-run, writes a clean final state and exits 0.
2. Step budget - a hard cap on the number of tool calls per run.
3. Wall-clock budget - a hard cap on run duration in seconds.

The agent only ever stops *cleanly*: the orchestrator catches
``Stopped`` / ``BudgetExhausted``, records what finished and what was
skipped in the audit trail and in final_state.json, and exits 0.
"""
from __future__ import annotations

import os
import time


class Stopped(Exception):
    """Raised when the STOP kill switch is triggered."""

    def __init__(self, source: str):
        super().__init__(f"kill switch triggered by {source}")
        self.source = source


class BudgetExhausted(Exception):
    """Raised when a step or wall-clock budget is exceeded."""

    def __init__(self, kind: str, limit, used):
        super().__init__(f"{kind} budget exhausted ({used}/{limit})")
        self.kind = kind
        self.limit = limit
        self.used = used


class KillSwitch:
    def __init__(self, run_dir: str, max_steps: int = 25,
                 max_seconds: float | None = None,
                 extra_stop_file: str | None = None):
        self.run_dir = run_dir
        self.max_steps = max_steps
        self.max_seconds = max_seconds
        self.steps_used = 0
        self.started = time.monotonic()
        self.stop_paths = [
            os.path.join(run_dir, "STOP"),
            os.path.join(os.getcwd(), "STOP"),
        ]
        if extra_stop_file:
            self.stop_paths.append(extra_stop_file)

    def stop_triggered(self) -> str | None:
        """Return the path of the STOP file that fired, or None."""
        for p in self.stop_paths:
            if os.path.exists(p):
                return p
        return None

    def check(self):
        """Raise Stopped/BudgetExhausted if any stop condition holds."""
        src = self.stop_triggered()
        if src:
            raise Stopped(src)
        if self.max_seconds is not None:
            elapsed = time.monotonic() - self.started
            if elapsed > self.max_seconds:
                raise BudgetExhausted("wall-clock", self.max_seconds,
                                      round(elapsed, 2))

    def step(self, what: str = "tool-call"):
        """Account for one tool call; raises if a budget is blown."""
        self.check()
        self.steps_used += 1
        if self.steps_used > self.max_steps:
            raise BudgetExhausted("step", self.max_steps, self.steps_used)

    def wait(self, seconds: float):
        """Sleep in small increments so the kill switch stays responsive."""
        end = time.monotonic() + seconds
        while True:
            self.check()
            remaining = end - time.monotonic()
            if remaining <= 0:
                return
            time.sleep(min(0.1, remaining))
