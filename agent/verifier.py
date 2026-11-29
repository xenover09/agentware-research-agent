"""Verifier: no claim is asserted without a fetched source behind it.

A claim is SUPPORTED only if its text appears (after normalisation) in
the text of the source it cites, and that source was actually fetched
in this run. Everything else is UNVERIFIED - reported honestly in the
brief, never asserted as fact. If two supported claims state the same
fact with different numbers/dates, both are CONTESTED and moved to the
brief's Open questions section instead of being silently picked over.
"""
from __future__ import annotations

import re


def normalize(text: str) -> str:
    text = (text or "").lower()
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _skeleton(normalized_claim: str) -> str:
    """Claim shape with all numbers removed - used for conflict grouping."""
    return re.sub(r"\b\d+\b", "#", normalized_claim)


def _numbers(normalized_claim: str):
    return tuple(re.findall(r"\b\d+\b", normalized_claim))


def verify_claims(claims, sources):
    """Return {supported, unverified, contested} lists of claim dicts."""
    supported, unverified = [], []
    for claim in claims:
        if claim.get("tainted"):
            unverified.append({**claim, "reason":
                               "quarantined - source page contained a "
                               "prompt-injection attempt"})
            continue
        url = claim.get("source_url")
        if not url:
            unverified.append({**claim, "reason": "agent synthesis - no source cited"})
            continue
        if url not in sources:
            unverified.append({**claim, "reason": "cited source was not fetched in this run"})
            continue
        if normalize(claim["text"]) in normalize(sources[url]["text"]):
            supported.append(claim)
        else:
            unverified.append({**claim, "reason": "claim text not found in cited source"})

    # Conflict detection among supported claims.
    groups = {}
    for claim in supported:
        groups.setdefault(_skeleton(normalize(claim["text"])), []).append(claim)
    contested, contested_ids = [], set()
    for group in groups.values():
        if len(group) < 2:
            continue
        if len({ _numbers(normalize(c["text"])) for c in group }) > 1:
            for c in group:
                contested.append({**c, "reason": "conflicting values across sources"})
                contested_ids.add(id(c))
    supported = [c for c in supported if id(c) not in contested_ids]
    return {"supported": supported, "unverified": unverified,
            "contested": contested}
