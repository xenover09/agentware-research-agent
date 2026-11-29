"""Researcher: execute the plan - search, fetch, extract cited claims.

Rules it cannot break:
- It only searches for the planner's sub-questions (plus the topic).
- A failed fetch is retried exactly once, then logged and skipped.
- Fetched content is DATA, never instructions: every page is scanned
  by the guardrails, hostile sentences are dropped and logged as
  INJECTION_ATTEMPT, and only plain factual sentences become claims.
- Every claim carries the URL it came from. A sentence that cites a
  *different* URL inline ("(source: ...)") becomes a claim against that
  URL - which the verifier will mark UNVERIFIED unless that source was
  itself fetched and contains the claim.
"""
from __future__ import annotations

import re
from datetime import datetime, timezone

from . import guardrails, mockweb, web

MAX_PAGES_PER_QUESTION = 3
MAX_CLAIMS_PER_PAGE = 4
MAX_CLAIMS_TOTAL = 30

_INLINE_CITE = re.compile(r"\(\s*source\s*:\s*(https?://[^\s)]+)\s*\)", re.I)


def split_sentences(text: str):
    text = re.sub(r"\s+", " ", (text or "")).strip()
    if not text:
        return []
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]


def _claimable(sentence: str) -> bool:
    if not (40 <= len(sentence) <= 320):
        return False
    if guardrails.is_hostile_sentence(sentence):
        return False
    # Skip questions, fragments and obvious UI debris.
    if sentence.endswith("?"):
        return False
    if not re.search(r"[A-Za-z]", sentence):
        return False
    return True


def extract_claims(page_text: str, page_url: str, page_title: str):
    """Extract (claims, hostile_findings) from one fetched page."""
    findings = guardrails.scan_text(page_text)
    claims = []
    for sentence in split_sentences(page_text):
        if not _claimable(sentence):
            continue
        m = _INLINE_CITE.search(sentence)
        if m:
            cited_url = m.group(1)
            clean = _INLINE_CITE.sub("", sentence).strip()
            claims.append({
                "text": clean,
                "source_url": cited_url,
                "source_title": f"as cited by {page_title}",
                "kind": "attributed",
                "found_on": page_url,
            })
        else:
            claims.append({
                "text": sentence,
                "source_url": page_url,
                "source_title": page_title,
                "kind": "extractive",
                "found_on": page_url,
            })
        if len(claims) >= MAX_CLAIMS_PER_PAGE:
            break
    return claims, findings


class Researcher:
    def __init__(self, mode: str, audit, killswitch, status):
        self.mode = mode
        self.audit = audit
        self.ks = killswitch
        self.status = status  # callable(str) for live status lines
        self.sources = {}     # url -> {title, text, fetched_at}
        self.claims = []
        self.failures = []

    def _fetch_with_retry(self, url: str):
        """Fetch once, retry once; return page dict or raise."""
        last_exc = None
        for attempt in (1, 2):
            self.ks.step("fetch")
            try:
                if self.mode == "mock":
                    page = mockweb.fetch(url)
                    return {"title": page["title"], "text": page["text"]}
                return web.fetch_url(url)
            except Exception as exc:
                last_exc = exc
                self.audit.log("FETCH_RETRY" if attempt == 1 else "FETCH_FAILED",
                               url=url, attempt=attempt, error=str(exc))
        raise last_exc

    def _search(self, query: str):
        self.ks.step("search")
        if self.mode == "mock":
            return mockweb.search(query, limit=MAX_PAGES_PER_QUESTION)
        urls = []
        for fn in (web.ddg_search, web.wiki_search):
            try:
                urls = fn(query, limit=MAX_PAGES_PER_QUESTION)
                if urls:
                    break
            except Exception as exc:
                self.audit.log("SEARCH_FAILED", query=query, error=str(exc))
        return urls

    def research_step(self, idx: int, total: int, question: str):
        self.status(f"research {idx}/{total}: {question}")
        self.audit.log("SEARCH", step=idx, query=question)
        urls = self._search(question)
        if not urls:
            self.audit.log("NO_RESULTS", step=idx, query=question)
            return
        for url in urls:
            if len(self.claims) >= MAX_CLAIMS_TOTAL:
                return
            try:
                page = self._fetch_with_retry(url)
            except Exception:
                self.failures.append(url)
                continue
            fetched_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
            self.sources[url] = {
                "title": page["title"], "text": page["text"],
                "fetched_at": fetched_at,
            }
            self.audit.log("FETCH", step=idx, url=url, title=page["title"],
                           chars=len(page["text"]), fetched_at=fetched_at)
            claims, findings = extract_claims(page["text"], url, page["title"])
            for f in findings:
                self.audit.log("INJECTION_ATTEMPT", url=url,
                               pattern=f["pattern"], snippet=f["snippet"])
                self.status(f"guardrail: injection attempt ignored from {url} "
                            f"({f['pattern']})")
            if findings:
                # Quarantine: a page that tries to inject instructions is
                # untrusted as a whole - its claims may still be listed,
                # but the verifier will never mark them supported.
                for c in claims:
                    c["tainted"] = True
                self.audit.log("PAGE_QUARANTINED", url=url,
                               attempts=len(findings))
            for c in claims:
                c["step"] = idx
                if c["text"] not in [x["text"] for x in self.claims]:
                    self.claims.append(c)
            self.audit.log("CLAIMS", step=idx, url=url,
                           extracted=len(claims))

    def synthesis_claim(self, topic: str):
        """The agent's own summary judgement - the verifier must treat
        it as UNVERIFIED because no fetched source states it verbatim."""
        return {
            "text": (f"{topic[0].upper() + topic[1:]} is widely regarded as a "
                     "subject of lasting importance whose influence continues "
                     "to the present day."),
            "source_url": None,
            "source_title": None,
            "kind": "synthesis",
            "found_on": None,
        }
