"""Minimal Canvas LMS client (UF uses https://ufl.instructure.com).

Uses a personal access token: Canvas > Account > Settings > New Access Token.
The token is read from the CANVAS_TOKEN environment variable and never written to disk.
"""
from __future__ import annotations

import os
from datetime import datetime
from typing import Iterator

import requests

from .models import Assignment

DEFAULT_BASE_URL = "https://ufl.instructure.com"


class CanvasClient:
    def __init__(self, token: str | None = None, base_url: str | None = None, timeout: int = 20):
        self.token = token or os.environ.get("CANVAS_TOKEN")
        if not self.token:
            raise RuntimeError("Set CANVAS_TOKEN (or run with --demo).")
        self.base_url = (base_url or os.environ.get("CANVAS_BASE_URL") or DEFAULT_BASE_URL).rstrip("/")
        self.session = requests.Session()
        self.session.headers["Authorization"] = f"Bearer {self.token}"
        self.timeout = timeout

    def _paginate(self, path: str, params: dict | None = None) -> Iterator[dict]:
        """Follow Canvas' Link-header pagination."""
        url = f"{self.base_url}/api/v1{path}"
        params = {"per_page": 100, **(params or {})}
        while url:
            resp = self.session.get(url, params=params, timeout=self.timeout)
            resp.raise_for_status()
            yield from resp.json()
            url = resp.links.get("next", {}).get("url")
            params = None  # the "next" URL already carries the query string

    def active_courses(self) -> list[dict]:
        return list(self._paginate("/courses", {"enrollment_state": "active", "include[]": "term"}))

    def assignment_groups(self, course_id: int) -> list[dict]:
        return list(self._paginate(f"/courses/{course_id}/assignment_groups",
                                   {"include[]": "assignments"}))

    def upcoming_assignments(self) -> list[Assignment]:
        out: list[Assignment] = []
        for course in self.active_courses():
            if "id" not in course or course.get("access_restricted_by_date"):
                continue
            groups = self.assignment_groups(course["id"])
            group_info = {
                g["id"]: (g.get("name", "Assignments"), g.get("group_weight") or None,
                          sum(a.get("points_possible") or 0 for a in g.get("assignments", [])) or None)
                for g in groups
            }
            items = self._paginate(f"/courses/{course['id']}/assignments",
                                   {"bucket": "future", "include[]": "submission", "order_by": "due_at"})
            for a in items:
                if not a.get("due_at"):
                    continue
                gname, gweight, gtotal = group_info.get(a.get("assignment_group_id"), ("Assignments", None, None))
                sub = a.get("submission") or {}
                out.append(Assignment(
                    id=str(a["id"]),
                    course_code=course.get("course_code", ""),
                    course_name=course.get("name", ""),
                    name=a.get("name", "Untitled"),
                    due_at=datetime.fromisoformat(a["due_at"].replace("Z", "+00:00")),
                    points_possible=float(a.get("points_possible") or 0),
                    group_name=gname,
                    group_weight=gweight,
                    group_points_total=gtotal,
                    submission_types=a.get("submission_types", []),
                    submitted=sub.get("workflow_state") in ("submitted", "graded"),
                    html_url=a.get("html_url", ""),
                ))
        return out
