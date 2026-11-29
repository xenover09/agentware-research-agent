"""Live (free) web access: DuckDuckGo HTML search + Wikipedia + fetching.

Stdlib only (urllib), no API keys. Used only in --live mode; mock mode
never touches the network. Every failure is raised to the caller, which
retries once and then logs and moves on - a dead network degrades the
run, it never crashes it.
"""
from __future__ import annotations

import json
import re
import urllib.parse
import urllib.request
from html.parser import HTMLParser

UA = {"User-Agent": "DeepBriefResearchAgent/1.0 (educational; stdlib urllib)"}
TIMEOUT = 15


def _get(url: str) -> bytes:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
        return resp.read()


class _TextExtractor(HTMLParser):
    """Extract visible text; skip script/style and hidden elements."""

    SKIP_TAGS = {"script", "style", "noscript", "svg", "head"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self._skip_depth = 0

    def handle_starttag(self, tag, attrs):
        attrs_d = dict(attrs)
        style = (attrs_d.get("style") or "").replace(" ", "").lower()
        hidden = ("display:none" in style or "visibility:hidden" in style
                  or "hidden" in attrs_d)
        if tag in self.SKIP_TAGS or hidden:
            self._skip_depth += 1
        if tag in ("p", "div", "br", "li", "tr", "h1", "h2", "h3"):
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in self.SKIP_TAGS and self._skip_depth > 0:
            self._skip_depth -= 1

    def handle_data(self, data):
        if self._skip_depth == 0:
            self.parts.append(data)


def html_to_text(html: str) -> str:
    parser = _TextExtractor()
    try:
        parser.feed(html)
    except Exception:
        pass
    text = "".join(parser.parts)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n\s*\n+", "\n", text)
    return text.strip()


def fetch_url(url: str) -> dict:
    raw = _get(url)
    html = raw.decode("utf-8", errors="replace")
    title_m = re.search(r"<title[^>]*>(.*?)</title>", html, re.I | re.S)
    title = re.sub(r"\s+", " ", title_m.group(1)).strip() if title_m else url
    return {"title": title, "text": html_to_text(html)}


def ddg_search(query: str, limit: int = 3):
    """DuckDuckGo HTML endpoint search; returns a list of result URLs."""
    url = "https://html.duckduckgo.com/html/?q=" + urllib.parse.quote(query)
    html = _get(url).decode("utf-8", errors="replace")
    links = []
    for m in re.finditer(r'class="result__a"[^>]*href="([^"]+)"', html):
        href = m.group(1)
        if "uddg=" in href:
            href = urllib.parse.unquote(href.split("uddg=", 1)[1].split("&", 1)[0])
        if href.startswith("http") and href not in links:
            links.append(href)
        if len(links) >= limit:
            break
    return links


def wiki_search(query: str, limit: int = 3):
    """Wikipedia API search; returns a list of article URLs."""
    api = ("https://en.wikipedia.org/w/api.php?action=query&list=search"
           "&format=json&srlimit=%d&srsearch=%s"
           % (limit, urllib.parse.quote(query)))
    data = json.loads(_get(api).decode("utf-8", errors="replace"))
    out = []
    for hit in data.get("query", {}).get("search", []):
        title = hit["title"].replace(" ", "_")
        out.append("https://en.wikipedia.org/wiki/" + urllib.parse.quote(title))
    return out
