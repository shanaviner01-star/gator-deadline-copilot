"""Gator Deadline Copilot: prioritizes UF Canvas assignments and plans study time."""
from .models import Assignment, StudyBlock
from .priority import score_assignments
from .planner import build_plan

__all__ = ["Assignment", "StudyBlock", "score_assignments", "build_plan"]
__version__ = "1.0.0"
