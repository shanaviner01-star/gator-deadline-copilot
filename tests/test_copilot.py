from datetime import datetime, timedelta, timezone

from copilot.demo import demo_assignments
from copilot.models import Assignment
from copilot.planner import build_plan
from copilot.priority import estimate_effort, grade_share, score_assignments

NOW = datetime(2026, 12, 14, 10, 0, tzinfo=timezone.utc)  # a Monday


def make(name="HW", days=3.0, pts=20, weight=20, total=200, group="Homework", submitted=False):
    return Assignment(id=name, course_code="ISM 4212", course_name="DB", name=name,
                      due_at=NOW + timedelta(days=days), points_possible=pts, group_name=group,
                      group_weight=weight, group_points_total=total, submitted=submitted)


def test_grade_share_uses_canvas_group_weights():
    # 100 of 300 exam points in a 50% group = 16.7% of the course grade
    assert round(grade_share(make(pts=100, weight=50, total=300)), 1) == 16.7


def test_effort_estimates_by_assignment_type():
    assert estimate_effort(make(name="Exam 2")) == 6.0
    assert estimate_effort(make(name="Quiz 4", group="Quizzes")) == 1.0
    assert estimate_effort(make(name="Discussion 9", group="Discussions")) == 0.75


def test_sooner_and_heavier_items_rank_higher():
    soon = make(name="soon", days=0.5)
    later = make(name="later", days=10)
    ranked = score_assignments([later, soon], NOW)
    assert [a.name for a in ranked] == ["soon", "later"]


def test_submitted_work_is_skipped():
    ranked = score_assignments([make(name="done", submitted=True), make(name="open")], NOW)
    assert [a.name for a in ranked] == ["open"]


def test_overdue_is_flagged():
    a = score_assignments([make(days=-1)], NOW)[0]
    assert a.tier == "Overdue" and a.risk == "high"


def test_planner_never_exceeds_daily_capacity_and_respects_deadlines():
    ranked = score_assignments(demo_assignments(NOW), NOW)
    plan = build_plan(ranked, NOW)
    for day in plan["workload"]:
        assert day["planned_hours"] <= day["capacity"] + 1e-9
    due = {a.id: a.due_at.date().isoformat() for a in ranked}
    for b in plan["blocks"]:
        assert b["date"] <= due[b["assignment_id"]]


def test_planner_reports_conflicts_when_overloaded():
    crunch = [make(name=f"Exam {i}", days=1, pts=100, weight=50, total=300, group="Exams") for i in range(4)]
    plan = build_plan(score_assignments(crunch, NOW), NOW)
    assert plan["conflicts"], "24 hours of exams in one day should not fit"


def test_more_study_hours_removes_conflicts():
    ranked = score_assignments(demo_assignments(NOW), NOW)
    tight = build_plan(ranked, NOW, weekday_hours=2, weekend_hours=2)
    roomy = build_plan(ranked, NOW, weekday_hours=8, weekend_hours=8)
    tight_h = sum(c["unscheduled_hours"] for c in tight["conflicts"])
    roomy_h = sum(c["unscheduled_hours"] for c in roomy["conflicts"])
    assert tight_h > roomy_h


def test_score_breakdown_is_stored():
    a = score_assignments([make(days=2)], NOW)[0]
    assert 0 < a.urgency <= 1 and 0 <= a.impact <= 1 and 0 <= a.pressure <= 1
