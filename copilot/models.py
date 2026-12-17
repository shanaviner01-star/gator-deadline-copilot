"""Data models shared across the copilot."""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import Optional


@dataclass
class Assignment:
    """One upcoming Canvas assignment, normalized from the Canvas API (or demo data)."""

    id: str
    course_code: str
    course_name: str
    name: str
    due_at: datetime
    points_possible: float
    group_name: str = "Assignments"
    group_weight: Optional[float] = None      # % of final grade for this assignment group (Canvas weighting)
    group_points_total: Optional[float] = None  # total points in that group, used to get this item's grade share
    submission_types: list[str] = field(default_factory=list)
    submitted: bool = False
    html_url: str = ""
    est_hours: Optional[float] = None         # filled by the effort estimator if missing

    # Filled in by priority.score_assignments
    grade_share: float = 0.0                  # % of the final course grade this item is worth
    hours_left: float = 0.0
    urgency: float = 0.0                      # 0-1, from time left
    impact: float = 0.0                       # 0-1, from grade share
    pressure: float = 0.0                     # 0-1, from effort vs. time left
    priority: float = 0.0
    tier: str = ""
    risk: str = ""
    reasons: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        d = asdict(self)
        d["due_at"] = self.due_at.isoformat()
        return d


@dataclass
class StudyBlock:
    """A chunk of time the planner reserved for an assignment on a given day."""

    date: str
    assignment_id: str
    course_code: str
    assignment_name: str
    hours: float

    def to_dict(self) -> dict:
        return asdict(self)
