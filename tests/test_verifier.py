import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from agent.verifier import verify_claims

SOURCES = {
    "https://example.org/press": {
        "title": "Press",
        "text": "Gutenberg built his press in Mainz around 1440. "
                "The festival was first held in 1902.",
        "fetched_at": "2026-11-29T00:00:00+00:00",
    },
    "https://example.org/other": {
        "title": "Other",
        "text": "The festival was first held in 1952.",
        "fetched_at": "2026-11-29T00:00:00+00:00",
    },
}


def claim(text, url, kind="extractive"):
    return {"text": text, "source_url": url, "source_title": "T",
            "kind": kind, "found_on": url}


class VerifierTests(unittest.TestCase):
    def test_supported_claim(self):
        out = verify_claims(
            [claim("Gutenberg built his press in Mainz around 1440.",
                   "https://example.org/press")], SOURCES)
        self.assertEqual(len(out["supported"]), 1)
        self.assertEqual(len(out["unverified"]), 0)

    def test_claim_without_source_is_unverified(self):
        out = verify_claims([claim("Anything at all.", None, "synthesis")],
                            SOURCES)
        self.assertEqual(len(out["unverified"]), 1)

    def test_claim_citing_unfetched_source_is_unverified(self):
        out = verify_claims(
            [claim("Gutenberg built his press in Mainz around 1440.",
                   "https://never-fetched.example/x")], SOURCES)
        self.assertEqual(len(out["unverified"]), 1)
        self.assertIn("not fetched", out["unverified"][0]["reason"])

    def test_claim_not_in_source_is_unverified(self):
        out = verify_claims(
            [claim("Gutenberg built his press in Venice around 1440.",
                   "https://example.org/press")], SOURCES)
        self.assertEqual(len(out["unverified"]), 1)

    def test_conflicting_claims_are_contested(self):
        out = verify_claims(
            [claim("The festival was first held in 1902.",
                   "https://example.org/press"),
             claim("The festival was first held in 1952.",
                   "https://example.org/other")], SOURCES)
        self.assertEqual(len(out["contested"]), 2)
        self.assertEqual(len(out["supported"]), 0)


if __name__ == "__main__":
    unittest.main()
