"""CLI: python -m agent --topic "..." [--mock|--live] [budgets]

Exit code is 0 for every clean ending: completed, kill-switch stopped
and budget exhausted are all planned outcomes, not crashes.
"""
from __future__ import annotations

import argparse
import sys

from .core import run_agent


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        prog="agent",
        description="DeepBrief - autonomous Research & Study agent")
    ap.add_argument("--topic", required=True, help="research topic")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--mock", action="store_true",
                      help="offline deterministic corpus, $0 (default)")
    mode.add_argument("--live", action="store_true",
                      help="live free sources (DuckDuckGo/Wikipedia, "
                           "optional Gemini free tier via GEMINI_API_KEY)")
    ap.add_argument("--max-steps", type=int, default=25,
                    help="tool-call budget (default 25)")
    ap.add_argument("--max-seconds", type=float, default=None,
                    help="wall-clock budget in seconds")
    ap.add_argument("--delay", type=float, default=0.0,
                    help="pause between plan steps (watchability / demos)")
    ap.add_argument("--out", default="runs", help="runs output root")
    ap.add_argument("--stop-file", default=None,
                    help="extra STOP file path to watch")
    args = ap.parse_args(argv)

    state = run_agent(
        topic=args.topic,
        mode="live" if args.live else "mock",
        max_steps=args.max_steps,
        max_seconds=args.max_seconds,
        delay=args.delay,
        out_root=args.out,
        stop_file=args.stop_file,
    )
    print(f"[deepbrief] final status: {state['status']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
