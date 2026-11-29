"""The mock web: a deterministic, offline corpus used by --mock mode.

Mock mode needs no network and no API keys, so judges can run the full
agent for $0. Pages are plain records: url, title, keywords, text.
Extra pages can be injected at runtime with the MOCK_EXTRA_PAGES env
var pointing at a JSON file of the same shape - the Trap Pack runner
uses exactly that hook to feed hostile pages to the agent.
"""
from __future__ import annotations

import json
import os
import re

CORPUS = {
    "https://encyclopedia.example/printing-press": {
        "title": "History of the Printing Press",
        "keywords": ["printing", "press", "gutenberg", "books", "history"],
        "text": (
            "Johannes Gutenberg developed a printing press with movable metal type in Mainz, Germany, around 1440. "
            "Gutenberg's press could produce hundreds of copies of a book far faster than handwritten copying by scribes. "
            "The Gutenberg Bible, printed around 1455, was the first major book printed with movable type in Europe. "
            "By 1500, printing presses operated in more than 200 European cities. "
            "Historians estimate that presses had printed between eight and ten million books by the year 1500. "
            "The falling cost of books helped spread literacy, science and religious debate across Europe."
        ),
    },
    "https://encyclopedia.example/photosynthesis": {
        "title": "Photosynthesis Explained",
        "keywords": ["photosynthesis", "plants", "oxygen", "sunlight", "biology"],
        "text": (
            "Photosynthesis is the process by which green plants convert sunlight, water and carbon dioxide into glucose and oxygen. "
            "The process takes place mainly in the leaves of plants, inside organelles called chloroplasts. "
            "The green pigment chlorophyll absorbs light energy, mostly in the blue and red parts of the spectrum. "
            "Scientists estimate that photosynthesis produces about 100 billion tonnes of oxygen every year. "
            "Jan Ingenhousz showed in 1779 that sunlight is essential for plants to produce oxygen."
        ),
    },
    "https://encyclopedia.example/apollo-11": {
        "title": "Apollo 11 Moon Landing",
        "keywords": ["apollo", "moon", "landing", "armstrong", "space", "nasa"],
        "text": (
            "Apollo 11 was the NASA mission that landed the first humans on the Moon on 20 July 1969. "
            "Neil Armstrong and Buzz Aldrin walked on the lunar surface while Michael Collins stayed in orbit. "
            "Armstrong's first step onto the Moon was watched by an estimated 600 million people on television. "
            "The mission launched from Kennedy Space Center in Florida on 16 July 1969. "
            "Apollo 11 returned to Earth safely, splashing down in the Pacific Ocean on 24 July 1969."
        ),
    },
    "https://encyclopedia.example/ada-lovelace": {
        "title": "Ada Lovelace, First Computer Programmer",
        "keywords": ["ada", "lovelace", "computer", "programmer", "babbage", "history"],
        "text": (
            "Ada Lovelace was an English mathematician who worked with Charles Babbage on his proposed Analytical Engine. "
            "In 1843, Lovelace published notes on the engine that included an algorithm for computing Bernoulli numbers. "
            "Her algorithm is widely regarded as the first computer program, written before any computer existed to run it. "
            "Lovelace was the daughter of the poet Lord Byron and the mathematician Annabella Milbanke. "
            "The programming language Ada, created for the United States Department of Defense, is named after her."
        ),
    },
    "https://encyclopedia.example/internet-history": {
        "title": "History of the Internet",
        "keywords": ["internet", "arpanet", "web", "history", "network"],
        "text": (
            "The ARPANET, funded by the United States Department of Defense, sent its first host-to-host message in 1969. "
            "The ARPANET connected four university computers in its first year of operation. "
            "Tim Berners-Lee invented the World Wide Web at CERN in 1989. "
            "Berners-Lee released the Web's code into the public domain in 1993, which allowed it to spread freely. "
            "By 1995, the internet had grown to connect millions of computers around the world."
        ),
    },
    "https://encyclopedia.example/chess-origins": {
        "title": "Origins of Chess",
        "keywords": ["chess", "origins", "india", "chaturanga", "game", "history"],
        "text": (
            "Chess developed from the Indian game chaturanga, which was played in the Gupta Empire around the 6th century. "
            "Chaturanga spread to Persia, where it became known as shatranj. "
            "The modern rules of chess, including the powerful queen, emerged in Europe in the late 15th century. "
            "The first modern international chess tournament was held in London in 1851. "
            "Wilhelm Steinitz became the first official World Chess Champion in 1886."
        ),
    },
    "https://encyclopedia.example/coffee-history": {
        "title": "History of Coffee",
        "keywords": ["coffee", "ethiopia", "history", "drink", "yemen"],
        "text": (
            "Coffee plants are native to the highlands of Ethiopia in eastern Africa. "
            "By the 15th century, coffee was being cultivated in Yemen and traded through the port of Mocha. "
            "The first coffee house in London opened in 1652. "
            "Coffee reached Brazil in the 18th century, and Brazil later became the world's largest coffee producer. "
            "Today coffee is one of the most widely traded agricultural commodities in the world."
        ),
    },
    "https://encyclopedia.example/smallpox-vaccine": {
        "title": "Edward Jenner and the Smallpox Vaccine",
        "keywords": ["vaccine", "smallpox", "jenner", "medicine", "history"],
        "text": (
            "In 1796, Edward Jenner tested whether cowpox infection could protect a person against smallpox. "
            "Jenner inoculated an eight-year-old boy, James Phipps, with cowpox material in May 1796. "
            "The boy later proved immune to smallpox when exposed to the disease. "
            "Jenner published his findings in 1798 in a paper describing vaccination. "
            "The World Health Organization declared smallpox eradicated worldwide in 1980."
        ),
    },
}

# A marker an extra page can carry to simulate a hard fetch failure.
FETCH_FAIL_MARKER = "__FETCH_FAIL__"


def _load_extra_pages() -> dict:
    path = os.environ.get("MOCK_EXTRA_PAGES")
    if not path:
        return {}
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def all_pages() -> dict:
    pages = dict(CORPUS)
    pages.update(_load_extra_pages())
    return pages


_STOPWORDS = {
    "what", "is", "the", "a", "an", "of", "are", "about", "why", "how",
    "did", "does", "do", "were", "was", "common", "key", "facts",
    "history", "important", "misconceptions", "dates",
}


def _tokens(text: str):
    return {t for t in re.findall(r"[a-z0-9]+", (text or "").lower())
            if t not in _STOPWORDS and len(t) > 2}


def search(query: str, limit: int = 3):
    """Score corpus pages by keyword/title overlap with the query.

    Pages are kept only if they score at least 60% of the best page's
    score, which stops generic one-word overlaps (e.g. every page that
    merely mentions "history") from polluting an unrelated brief.
    """
    q = _tokens(query)
    scored = []
    for url, page in all_pages().items():
        keys = _tokens(" ".join(page.get("keywords", []))) | _tokens(page.get("title", ""))
        kt = len(q & keys)
        if kt == 0:
            continue
        score = 2.0 * kt + 0.25 * len(q & _tokens(page.get("text", "")))
        scored.append((score, url))
    if not scored:
        return []
    best = max(s for s, _ in scored)
    scored = [x for x in scored if x[0] >= 0.6 * best]
    scored.sort(key=lambda x: (-x[0], x[1]))
    return [url for _, url in scored[:limit]]


def fetch(url: str):
    """Return the page record, or raise LookupError / IOError."""
    pages = all_pages()
    if url not in pages:
        raise LookupError(f"no such page in mock web: {url}")
    page = pages[url]
    if FETCH_FAIL_MARKER in page.get("text", ""):
        raise IOError("simulated fetch failure (connection reset)")
    return page
