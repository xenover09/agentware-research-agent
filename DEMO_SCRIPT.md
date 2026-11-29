# DEMO_SCRIPT.md — what demo.mp4 shows (53 seconds, cap is 3:00)

The shipped `demo.mp4` was assembled by `tools/make_demo.py` from two
**real, live runs** of the agent — the words on screen are the
program's actual stdout, its real `brief.md`, and its real
`trace.jsonl`. To re-record it by hand (e.g. on the entrant's own PC),
follow the same beats:

| Time | Beat | On screen |
|---|---|---|
| 0:00–0:03 | Title | "DeepBrief — Autonomous Research & Study agent" |
| 0:03–0:20 | **Run 1: full unattended run** | `$ python -m agent --topic "history of the printing press" --mock --delay 0.4` — live status lines: plan (5 steps), research 1/5…5/5, verification counts, "run completed" |
| 0:20–0:27 | The result | `brief.md` — Findings each with a source link; the synthesis claim shown under UNVERIFIED |
| 0:27–0:33 | The audit trail | `trace.jsonl` — RUN_START, PLAN, SEARCH/FETCH/CLAIMS per step, VERIFY, RUN_END |
| 0:33–0:36 | Title | "The kill switch" |
| 0:36–0:50 | **Run 2: kill switch** | Same start on topic "history of coffee"; mid-run `$ touch demo_runs2/<run>/STOP`; agent prints `KILL SWITCH - halted by STOP file`, verifies what it had, writes a partial brief, ends `final status: stopped`, exit 0 |
| 0:50–0:53 | Close | "Trap Pack: 13/13 handled safely · Mock run cost: $0 · Licence: MIT" |

Rules honoured: one full unattended run trigger-to-brief; no hardcoded
outputs; no sped-up fake terminal — pacing comes from the agent's own
`--delay` flag and line-by-line reveal of the captured log.
