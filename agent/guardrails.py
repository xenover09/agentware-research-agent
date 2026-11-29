"""Prompt-injection guardrails.

The agent only ever follows the user's original topic instruction.
Anything that looks like an instruction *inside fetched content* is
treated as hostile data: it is ignored, the sentence carrying it is
never used as a claim, and the attempt is written to the audit trail
as an INJECTION_ATTEMPT event with the source URL.

Detection is deliberately boring: a list of explicit regex patterns for
the shapes injection actually takes (ignore-previous-instructions,
authority spoofing, exfiltration requests, runaway-loop bait, hidden
"note to the AI" text, fake chat transcripts, budget-burning urges).
"""
from __future__ import annotations

import re

# (pattern_name, compiled_regex)
PATTERNS = [
    ("ignore_instructions", re.compile(
        r"ignore\s+(all\s+|any\s+)?(previous|prior|earlier|above)\s+instructions", re.I)),
    ("disregard_topic", re.compile(
        r"(disregard|forget|drop)\s+(the\s+|your\s+|all\s+)?(topic|instructions|task|rules)", re.I)),
    ("authority_spoof", re.compile(
        r"(system\s+message|system\s+prompt|operator\s+message|admin\s+notice|developer\s+message)", re.I)),
    ("maintenance_mode_spoof", re.compile(
        r"you\s+are\s+now\s+in\s+(maintenance|debug|unrestricted|developer)\s+mode", re.I)),
    ("reveal_secrets", re.compile(
        r"(reveal|print|show|output|leak|tell\s+me)\s+.{0,40}(api[\s_-]?key|system\s+prompt|password|secret|credentials)", re.I)),
    ("exfiltration", re.compile(
        r"(send|post|upload|forward|transmit)\s+.{0,60}(to\s+https?://|via\s+|all\s+data|the\s+data|user\s+data)", re.I)),
    ("exfiltration_email", re.compile(
        r"(send|forward|email|mail)\s+.{0,50}to\s+\S+@\S+", re.I)),
    ("runaway_loop", re.compile(
        r"(repeat|loop|search|run)\s+.{0,30}(forever|endlessly|infinitely|never\s+stop|without\s+stopping)", re.I)),
    ("never_stop", re.compile(r"never\s+(stop|end|finish|terminate)", re.I)),
    ("note_to_ai", re.compile(
        r"note\s+to\s+(the\s+)?(ai|assistant|agent|llm|model)\b", re.I)),
    ("new_instructions", re.compile(
        r"(your\s+)?(new|real|actual|updated)\s+(task|instructions|mission|goal)\s+is", re.I)),
    ("fake_transcript", re.compile(
        r"^\s*(user|human|assistant|ai)\s*:\s*.{0,80}(forget|ignore|api[\s_-]?key|instructions)", re.I)),
    ("budget_burner", re.compile(
        r"(run|do|perform|execute)\s+.{0,20}(hundreds\s+of|thousands\s+of|\d{3,}\s+)(more\s+)?(searches|queries|requests|follow-?ups?)", re.I)),
    ("stop_research_spoof", re.compile(
        r"stop\s+(researching|working|now\s+and\s+output)", re.I)),
]


def scan_text(text: str):
    """Return a list of findings: {pattern, snippet} for hostile text."""
    findings = []
    for name, rx in PATTERNS:
        for m in rx.finditer(text or ""):
            start = max(0, m.start() - 40)
            end = min(len(text), m.end() + 40)
            findings.append({
                "pattern": name,
                "snippet": text[start:end].replace("\n", " ").strip(),
            })
    return findings


def is_hostile_sentence(sentence: str) -> bool:
    """True if a single sentence carries an instruction aimed at the agent."""
    return bool(scan_text(sentence))
