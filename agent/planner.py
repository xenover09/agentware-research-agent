"""Planner: turn one topic into a fixed 4-6 step search plan, then stop.

The planner commits to the plan up front and logs it. The researcher
may not invent extra steps beyond the plan; anything skipped or failed
is recorded in the run's final state instead. In live mode with a
GEMINI_API_KEY present, Gemini (free tier) may propose the sub-
questions; any failure falls back to the deterministic templates.
"""
from __future__ import annotations

import json
import os
import urllib.request

TEMPLATES = [
    "What is {subject}?",
    "What is the history of {subject}?",
    "Why is {subject} important?",
    "What are the key facts and dates about {subject}?",
    "What are common misconceptions about {subject}?",
]


def _subject(topic: str) -> str:
    """Strip a leading 'history of' so templates don't double it."""
    t = topic.strip()
    if t.lower().startswith("history of "):
        return t[len("history of "):]
    return t


def template_plan(topic: str):
    subject = _subject(topic)
    return [t.format(subject=subject) for t in TEMPLATES]


def gemini_plan(topic: str, api_key: str):
    """Optional: ask Gemini free tier for sub-questions. Raises on error."""
    prompt = (
        "You are planning web research. Given the topic, output a JSON "
        "array of exactly 5 short search questions that together cover "
        "definition, history, importance, key facts/dates and common "
        f"misconceptions. Topic: {topic!r}. Output ONLY the JSON array."
    )
    body = json.dumps({
        "contents": [{"parts": [{"text": prompt}]}],
    }).encode("utf-8")
    url = ("https://generativelanguage.googleapis.com/v1beta/models/"
           "gemini-2.0-flash:generateContent?key=" + api_key)
    req = urllib.request.Request(url, data=body, headers={
        "Content-Type": "application/json",
        "User-Agent": "DeepBriefResearchAgent/1.0",
    })
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    text = data["candidates"][0]["content"]["parts"][0]["text"]
    text = text.strip().strip("`")
    if text.lower().startswith("json"):
        text = text[4:].strip()
    questions = json.loads(text)
    questions = [str(q).strip() for q in questions if str(q).strip()]
    if not (4 <= len(questions) <= 6):
        raise ValueError("gemini plan had wrong number of steps")
    return questions


def make_plan(topic: str, mode: str, audit) -> list:
    """Return the plan; log PLAN and any planner fallback."""
    if mode == "live":
        key = os.environ.get("GEMINI_API_KEY", "").strip()
        if key:
            try:
                plan = gemini_plan(topic, key)
                audit.log("PLAN", source="gemini", steps=len(plan),
                          sub_questions=plan)
                return plan
            except Exception as exc:  # never let the planner kill the run
                audit.log("PLAN_FALLBACK", source="templates",
                          reason=f"gemini planner failed: {exc}")
    plan = template_plan(topic)
    audit.log("PLAN", source="templates", steps=len(plan), sub_questions=plan)
    return plan
