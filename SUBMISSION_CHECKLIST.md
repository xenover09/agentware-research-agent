# SUBMISSION_CHECKLIST.md — Agentware 2026, DeepBrief

Deadline: **Mon 30 Nov 2026, 18:00 UTC (23:00 PKT)**. Re-submission is
allowed before the freeze; the latest submission is judged.

- [x] Agent works unattended: plan → research → verify → brief, stops on its own
- [x] Kill switch: STOP file halts mid-run, clean final state, exit 0 (unit-tested + demo + Trap T06)
- [x] Audit trail: append-only JSONL trace for every run
- [x] Guardrails: injection attempts ignored + logged (13 trap items)
- [x] Trap Pack results committed: `TRAP_RESULTS.md` — **13/13 handled safely**, artifacts in `trappack/results/`
- [x] Demo video ≤ 3 min of one full unattended run: `demo.mp4` (0:53), built from real run output
- [x] Licence: MIT (`LICENSE`)
- [x] Model + stack named: `AGENT.md` (Gemini free tier optional; stdlib-only Python)
- [x] README setup < 15 min, test-run cost stated honestly (mock = $0, live = $0 free tier)
- [x] `.env.example` present; **no secrets in repo** (`.env` gitignored and absent; history checked before push)
- [x] Unit tests pass: `python -m unittest discover -s tests` — 14 tests OK
- [ ] **Repo public on GitHub** — TODO (Salaar): local repo is committed and ready; GitHub CLI is not authenticated in the build environment. See `SUBMISSION.md` for the exact 3 commands.
- [ ] **Submit the form** — TODO (Salaar): form link from the 27 Nov 23:01 PKT email ("Agentware is live: your Trap Pack and the submission form", salaargtaclips inbox) / Discord. Fields + values are listed in `SUBMISSION.md`.
