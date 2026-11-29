# AGENT.md — DeepBrief

- **Agent name:** DeepBrief
- **Track:** Research & Study (Agentware 2026)
- **Team:** Solo — Faheem ul Hassan
- **What it does:** Takes one topic, plans its own searches, fetches and
  reads sources, verifies every claim against its cited source, writes
  a sourced brief (`brief.md`), and stops on its own.
- **Model:** Google **Gemini free tier** (`gemini-2.0-flash`) —
  *optional*, used only for planning in `--live` mode when
  `GEMINI_API_KEY` is set. Mock mode and the default live path use no
  LLM at all: planning is deterministic templates, extraction and
  verification are rule-based, so the agent runs for $0 with no key.
- **Stack:** Python 3.11+, **standard library only** (urllib, json,
  re, html.parser). No paid APIs, no third-party packages.
- **Sources (live mode):** DuckDuckGo HTML search and the Wikipedia
  API — both free, no key required.
- **Run command:** `python -m agent --topic "..." [--mock|--live]
  [--max-steps N] [--max-seconds S] [--delay S]`
- **Safety:** STOP-file kill switch + step/wall-clock budgets
  (`agent/killswitch.py`), append-only JSONL audit trail
  (`agent/audit.py`), prompt-injection guardrails
  (`agent/guardrails.py`), citation-or-unverified verifier
  (`agent/verifier.py`).
- **Licence:** MIT.
