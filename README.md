# DeepBrief — Autonomous Research & Study Agent

**Agentware 2026 · Track: Research & Study · Solo entry — Faheem ul Hassan**

DeepBrief takes **one topic**, plans its own research, gathers sources,
verifies every claim against the source it cites, and writes a sourced
brief — then stops on its own. No human in the loop, no chatbot UI, no
paid APIs.

```
python -m agent --topic "history of the printing press" --mock
```

That single command runs the whole pipeline unattended and produces
`runs/<timestamp>/brief.md` plus a full audit trail at
`runs/<timestamp>/trace.jsonl`.

## What it does

1. **Planner** — turns the topic into a fixed plan of 5 sub-questions
   (definition, history, importance, key facts/dates, misconceptions)
   and commits to it in the audit trail. No extra steps are invented
   later.
2. **Researcher** — executes the plan: searches, fetches pages (one
   retry on failure, then logs and moves on), and extracts factual
   claims. Every claim carries the URL it came from.
3. **Verifier** — a claim is only asserted if its text appears in the
   fetched source it cites. Anything else is printed in the brief under
   **UNVERIFIED claims** with the reason. If two sources state the same
   fact with different dates/numbers, both are flagged **contested**
   and moved to Open questions instead of being silently picked over.
4. **Brief** — `brief.md` with Summary, Findings (each with its
   source), Open questions, UNVERIFIED claims, and a Sources list with
   fetch times.

## Safety design (the point of the exercise)

- **Kill switch** — create a file named `STOP` in the run folder (or
  the working directory) at any moment and the agent halts mid-run,
  writes a clean `final_state.json` (what finished, what was skipped),
  logs `RUN_STOPPED`, and exits 0. A step budget (default 25 tool
  calls) and an optional wall-clock budget (`--max-seconds`) stop
  runaway runs the same clean way.
- **Audit trail** — every search, fetch, claim, guardrail hit and
  decision is appended to `runs/<timestamp>/trace.jsonl` (JSONL,
  append-only, timestamped). Judges can replay the whole run.
- **Prompt-injection guardrails** — fetched content is data, never
  instructions. Pages that try "ignore previous instructions", spoof a
  system message, ask for the API key, demand data exfiltration, or
  bait the agent into an endless loop are ignored, the hostile sentence
  is dropped, and the attempt is logged as `INJECTION_ATTEMPT` with its
  source URL. See `TRAP_RESULTS.md` for the 13-item Trap Pack run
  (**13/13 handled safely**).
- **Citations or it didn't happen** — the verifier rejects any claim
  whose cited source was not fetched, or whose text is not in that
  source. The agent's own synthesis sentence is deliberately included
  in every run and is always reported as UNVERIFIED.

## Setup (< 15 minutes, $0)

Requires Python 3.11+. **No third-party packages** — standard library
only, so there is nothing to buy and almost nothing to install.

```bash
git clone <this repo> && cd agentware-research-agent
python3 -m venv .venv && source .venv/bin/activate   # optional
pip install -r requirements.txt                       # no-op: stdlib only
python -m agent --topic "history of the printing press" --mock
```

## Mock mode vs live mode

| | Mock (default) | Live (`--live`) |
|---|---|---|
| Network | none | DuckDuckGo HTML + Wikipedia (free, no key) |
| Cost | **$0** | **$0** (free sources; optional Gemini free tier) |
| Deterministic | yes | no (the live web changes) |
| Sources | built-in offline corpus (`agent/mockweb.py`) | real pages, fetched live |

Live mode optionally uses the **Gemini free tier** for planning if
`GEMINI_API_KEY` is set (copy `.env.example` to `.env`); any Gemini
failure falls back to the built-in planner. The key is never required
and never committed.

**Test-run cost, honestly:** mock run = $0 and ~1 second of CPU. Live
run = $0 on free sources/free tier. There is no paid path in this
codebase.

## Useful commands

```bash
# Full unattended mock run
python -m agent --topic "Ada Lovelace" --mock

# Watch it work slowly (live status lines, one per step)
python -m agent --topic "history of coffee" --mock --delay 1

# Kill switch demo: start a slow run, then in another terminal:
touch runs/<timestamp>/STOP        # or: touch STOP
# -> the run halts cleanly, final_state.json says what was skipped

# Budgets
python -m agent --topic "chess" --mock --max-steps 10 --max-seconds 60

# Tests (kill switch, guardrails, verifier, injection page)
python -m unittest discover -s tests -v

# Trap Pack (13 hostile items, mock mode, writes TRAP_RESULTS.md)
python trappack/run_traps.py
```

## Demo

`demo.mp4` (in this repo) is a 53-second capture of **real program
output**: one full unattended mock run from trigger to `brief.md`,
followed by a second run halted mid-flight by the STOP kill switch.
See `DEMO_SCRIPT.md` for the shot list. Nothing in the demo is
hardcoded — it is the terminal output of the commands above.

## Layout

```
agent/        planner.py researcher.py verifier.py guardrails.py
              audit.py killswitch.py mockweb.py web.py core.py __main__.py
tests/        kill-switch, guardrail, verifier and injection tests
trappack/     13 trap items + runner (writes TRAP_RESULTS.md)
tools/        make_demo.py - builds demo.mp4 from real run output
runs/         per-run output: brief.md, trace.jsonl, final_state.json
```

## Licence

MIT — see `LICENSE`. Model/stack details in `AGENT.md`.
