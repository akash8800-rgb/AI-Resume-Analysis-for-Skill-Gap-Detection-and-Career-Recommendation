"""High-level analysis pipeline."""

from __future__ import annotations

from .matcher import rank_roles
from .models import AnalysisResult
from .quality import evaluate_resume
from .skills import SkillDictionary
from .models import Role
from .text_utils import word_count


def analyze_resume(
    text: str,
    *,
    filename: str,
    source_type: str,
    dictionary: SkillDictionary,
    roles: list[Role],
    page_count: int | None = None,
    warnings: list[str] | None = None,
) -> AnalysisResult:
    """Run skill extraction, gap analysis, role ranking, and readiness checks."""

    hits = dictionary.extract(text)
    role_scores = rank_roles(text, hits, roles, dictionary)
    checks = evaluate_resume(text)

    return AnalysisResult(
        filename=filename,
        source_type=source_type,
        text=text,
        word_count=word_count(text),
        skills=hits,
        role_scores=role_scores,
        checks=checks,
        page_count=page_count,
        warnings=list(warnings or []),
    )
