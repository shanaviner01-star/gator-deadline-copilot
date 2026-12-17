"""Realistic demo semester so the project runs without a Canvas login.

Due dates are generated relative to "now", so the demo always looks current.
Course codes mirror a UF Information Systems schedule; all data is made up.
"""
from __future__ import annotations

from datetime import datetime, timedelta

from .models import Assignment

# (course_code, course_name, {group: weight %})
COURSES = {
    "ISM 4212": ("Database Management", {"Exams": 50, "Projects": 30, "Homework": 20}),
    "ISM 4113": ("Systems Analysis & Design", {"Exams": 40, "Team Project": 40, "Quizzes": 20}),
    "ISM 4220": ("Business Data Communications", {"Exams": 45, "Labs": 35, "Discussions": 20}),
    "ENT 3003": ("Principles of Entrepreneurship", {"Pitch": 35, "Case Studies": 40, "Participation": 25}),
}

# (course, name, group, points, days_from_now, hour_of_day, group_points_total, submitted)
_ITEMS = [
    ("ISM 4212", "SQL Homework 6: Joins & Subqueries", "Homework", 20, 0, 23, 200, False),
    ("ISM 4113", "Quiz 8: UML Sequence Diagrams", "Quizzes", 10, 1, 9, 120, False),
    ("ISM 4220", "Lab 5: Subnetting & Packet Tracer", "Labs", 50, 1, 23, 350, False),
    ("ENT 3003", "Case Study: Warby Parker Go-to-Market", "Case Studies", 100, 2, 23, 400, False),
    ("ISM 4212", "Exam 2: Normalization & Indexing", "Exams", 100, 4, 18, 300, False),
    ("ISM 4220", "Discussion 9: Zero Trust Networks", "Discussions", 10, 3, 23, 140, False),
    ("ISM 4113", "Team Project Milestone 3: System Design Doc", "Team Project", 150, 6, 23, 500, False),
    ("ENT 3003", "Pitch Deck Draft", "Pitch", 50, 8, 23, 200, False),
    ("ISM 4212", "Project Phase 2: ER Diagram + Schema", "Projects", 75, 9, 23, 300, False),
    ("ISM 4220", "Exam 2", "Exams", 100, 11, 18, 200, False),
    ("ISM 4113", "Quiz 9: Use Case Modeling", "Quizzes", 10, 8, 9, 120, False),
    ("ENT 3003", "Weekly Reflection 11", "Participation", 5, 5, 23, 75, False),
    ("ISM 4212", "SQL Homework 5: Aggregates", "Homework", 20, -1, 23, 200, True),
    ("ISM 4220", "Lab 6: Wireshark Traffic Analysis", "Labs", 50, 13, 23, 350, False),
]


def demo_assignments(now: datetime | None = None) -> list[Assignment]:
    now = now or datetime.now().astimezone()
    out: list[Assignment] = []
    for i, (code, name, group, pts, days, hour, group_total, submitted) in enumerate(_ITEMS):
        course_name, weights = COURSES[code]
        due = (now + timedelta(days=days)).replace(hour=hour, minute=59 if hour == 23 else 0,
                                                   second=0, microsecond=0)
        out.append(Assignment(
            id=f"demo-{i + 1}",
            course_code=code,
            course_name=course_name,
            name=name,
            due_at=due,
            points_possible=pts,
            group_name=group,
            group_weight=weights.get(group),
            group_points_total=group_total,
            submission_types=["online_upload"],
            submitted=submitted,
            html_url=f"https://ufl.instructure.com/courses/demo/assignments/{i + 1}",
        ))
    return out
