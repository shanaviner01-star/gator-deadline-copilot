"""Priority scoring: what should I work on first?

Each assignment gets a 0-100 score from three signals:
  * urgency      - how close the deadline is (exponential decay, ~3-day half-life)
  * grade impact - share of the final course grade, using Canvas group weights
  * pressure     - estimated work hours compared with the time left

It also gets a tier (Overdue / Today / This week / Later), a risk flag,
and plain-English reasons, so the ranking is explainable, not a black box.
"""
from __future__ import annotations

import math
import re
from datetime import datetime

from .models import Assignment

# Keyword -> estimated hours of work. First match wins, so order matters.
EFFORT_RULES: list[tuple[str, float]] = [
    (r"\bexam|midterm|final\b", 6.0),
    (r"project|milestone|design doc|phase", 7.0),
    (r"pitch|deck|presentation", 5.0),
    (r"case study|paper|essay|report", 4.5),
    (r"\blab\b", 3.0),
    (r"homework|\bhw\b|problem set", 2.5),
    (r"quiz", 1.0),
    (r"discussion|reflection|participation", 0.75),
]
DEFAULT_EFFORT = 2.0

WEIGHTS = {"urgency": 0.50, "impact": 0.35, "pressure": 0.15}
URGENCY_HALF_LIFE_HOURS = 72.0
IMPACT_CAP = 15.0  # an item worth >=15% of a course grade gets the full impact score


def estimate_effort(a: Assignment) -> float:
    if a.est_hours:
        return a.est_hours
    text = f"{a.name} {a.group_name}".lower()
    for pattern, hours in EFFORT_RULES:
        if re.search(pattern, text):
            return hours
    return DEFAULT_EFFORT


def grade_share(a: Assignment) -> float:
    """Percent of the final course grade this assignment is worth."""
    if a.group_weight and a.group_points_total:
        return a.group_weight * a.points_possible / a.group_points_total
    # Unweighted course: fall back to a points-based guess (assume ~1000-pt course)
    return min(a.points_possible / 10.0, IMPACT_CAP)


def score_assignment(a: Assignment, now: datetime) -> Assignment:
    a.est_hours = estimate_effort(a)
    a.grade_share = round(grade_share(a), 2)
    a.hours_left = round((a.due_at - now).total_seconds() / 3600, 1)
    a.reasons = []

    if a.hours_left <= 0:
        a.urgency = 1.0
    else:
        a.urgency = math.exp(-math.log(2) * a.hours_left / URGENCY_HALF_LIFE_HOURS)
    impact = min(a.grade_share / IMPACT_CAP, 1.0)
    a.impact = round(impact, 3)

    # Roughly 4 focused hours per day available: how much of the runway does this eat?
    usable_hours = max(a.hours_left, 1) / 24 * 4
    pressure = min(a.est_hours / usable_hours, 1.0)
    a.pressure = round(pressure, 3)

    a.priority = round(100 * (WEIGHTS["urgency"] * a.urgency
                              + WEIGHTS["impact"] * impact
                              + WEIGHTS["pressure"] * pressure), 1)
    a.urgency = round(a.urgency, 3)

    # Tier
    if a.hours_left <= 0:
        a.tier = "Overdue"
    elif a.hours_left <= 24 or a.priority >= 70:
        a.tier = "Today"
    elif a.hours_left <= 24 * 7:
        a.tier = "This week"
    else:
        a.tier = "Later"

    # Risk: not enough runway for the estimated effort
    if a.hours_left <= 0:
        a.risk = "high"
    elif pressure >= 0.8:
        a.risk = "high"
    elif pressure >= 0.45:
        a.risk = "medium"
    else:
        a.risk = "low"

    # Explanations
    if a.hours_left <= 0:
        a.reasons.append("past due")
    elif a.hours_left < 24:
        a.reasons.append(f"due in {a.hours_left:.0f}h")
    else:
        a.reasons.append(f"due in {a.hours_left / 24:.1f} days")
    if a.grade_share >= 5:
        a.reasons.append(f"worth {a.grade_share:.1f}% of your {a.course_code} grade")
    a.reasons.append(f"~{a.est_hours:g}h of work")
    if a.risk == "high" and a.hours_left > 0:
        a.reasons.append("tight on time, start now")
    return a


def score_assignments(items: list[Assignment], now: datetime) -> list[Assignment]:
    open_items = [a for a in items if not a.submitted]
    scored = [score_assignment(a, now) for a in open_items]
    return sorted(scored, key=lambda a: (-a.priority, a.due_at))
