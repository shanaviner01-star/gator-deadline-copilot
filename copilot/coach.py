"""AI study coach note.

If OPENAI_API_KEY is set, asks an LLM (any OpenAI-compatible endpoint) for a short,
encouraging plan for today. Otherwise falls back to a rule-based note, so the
pipeline never breaks just because the AI step is unavailable.
"""
from __future__ import annotations

import json
import os

import requests

from .models import Assignment

SYSTEM_PROMPT = (
    "You are a calm, practical study coach for a University of Florida student. "
    "Given ranked assignments and a study plan, write 3-4 short sentences: what to "
    "start first today and why, one thing to watch this week, and one encouraging line. "
    "Use only the facts given. No markdown, no emojis."
)


def rule_based_note(ranked: list[Assignment], plan: dict) -> str:
    if not ranked:
        return "Nothing due in the next two weeks. Great time to get ahead on a project."
    top = ranked[0]
    parts = [f"Start with {top.name} for {top.course_code}: {', '.join(top.reasons)}."]
    heavy = max(plan["workload"], key=lambda d: d["planned_hours"], default=None)
    if heavy and heavy["planned_hours"] >= heavy["capacity"]:
        parts.append(f"{heavy['weekday']} is your heaviest day ({heavy['planned_hours']}h planned), "
                     "so front-load work before it.")
    if plan["conflicts"]:
        c = plan["conflicts"][0]
        parts.append(f"Heads up: {c['assignment_name']} still needs about {c['unscheduled_hours']}h "
                     "that doesn't fit your schedule. Consider starting it early or asking for help.")
    else:
        parts.append("Everything fits your schedule if you follow the plan.")
    return " ".join(parts)


def coach_note(ranked: list[Assignment], plan: dict) -> tuple[str, str]:
    """Returns (note, source) where source is 'llm' or 'rules'."""
    key = os.environ.get("OPENAI_API_KEY")
    if not key:
        return rule_based_note(ranked, plan), "rules"
    base = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    model = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
    facts = {
        "top_assignments": [
            {"course": a.course_code, "name": a.name, "tier": a.tier, "risk": a.risk,
             "priority": a.priority, "reasons": a.reasons} for a in ranked[:6]
        ],
        "workload": plan["workload"][:7],
        "conflicts": plan["conflicts"],
    }
    try:
        resp = requests.post(
            f"{base}/chat/completions",
            headers={"Authorization": f"Bearer {key}"},
            json={"model": model, "temperature": 0.4, "max_tokens": 220,
                  "messages": [{"role": "system", "content": SYSTEM_PROMPT},
                               {"role": "user", "content": json.dumps(facts)}]},
            timeout=30,
        )
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"].strip(), "llm"
    except Exception:  # never let the AI step break the digest
        return rule_based_note(ranked, plan), "rules"
