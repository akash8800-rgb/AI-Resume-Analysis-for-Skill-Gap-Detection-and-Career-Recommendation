"""Export helpers for Markdown, JSON, and CSV analysis reports."""

from __future__ import annotations

import csv
import io
import json
from datetime import datetime

from .models import AnalysisResult, RoleScore


def _focus_score(result: AnalysisResult, target_role_id: str | None) -> RoleScore:
    if target_role_id:
        score = result.score_for(target_role_id)
        if score:
            return score
    return result.best_match


def _escape_markdown(value: str) -> str:
    return str(value).replace("|", "\\|")


def result_to_dict(result: AnalysisResult, target_role_id: str | None = None) -> dict:
    """Build a stable, JSON-serialisable representation of a result."""

    focus = _focus_score(result, target_role_id)
    return {
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "source": {
            "filename": result.filename,
            "type": result.source_type,
            "pages": result.page_count,
            "words": result.word_count,
        },
        "snapshot": {
            "skills_found": result.skill_count,
            "best_role": result.best_match.role.title,
            "best_score": result.best_match.overall,
            "core_gaps_for_best_role": list(result.best_match.core_gaps),
            "readiness_score": result.readiness_score,
        },
        "focus_role": {
            "id": focus.role.id,
            "title": focus.role.title,
            "overall": focus.overall,
            "skill_coverage": focus.coverage,
            "text_similarity": focus.similarity,
            "matched_skills": list(focus.matched_skills),
            "missing_skills": [
                {"skill": item.skill, "priority": item.priority, "weight": item.weight}
                for item in focus.missing
            ],
            "learning_roadmap": list(focus.role.learning_roadmap),
        },
        "role_ranking": [
            {
                "rank": index,
                "id": score.role.id,
                "title": score.role.title,
                "overall": score.overall,
                "skill_coverage": score.coverage,
                "text_similarity": score.similarity,
                "matched_skills": list(score.matched_skills),
                "missing_skills": list(score.missing_skills),
                "core_gaps": list(score.core_gaps),
            }
            for index, score in enumerate(result.role_scores, start=1)
        ],
        "skills": [
            {
                "name": hit.skill.name,
                "category": hit.skill.category,
                "mentions": hit.count,
                "matched_as": list(hit.matched_terms),
                "evidence": list(hit.contexts),
            }
            for hit in sorted(result.skills.values(), key=lambda item: (item.skill.category, item.skill.name))
        ],
        "resume_checks": [
            {
                "label": check.label,
                "status": check.status,
                "detail": check.detail,
                "tip": check.tip,
            }
            for check in result.checks
        ],
        "disclaimer": (
            "Scores are decision-support indicators based on a curated dataset. "
            "They are not guarantees of job suitability or automated hiring decisions."
        ),
    }


def build_json_report(result: AnalysisResult, target_role_id: str | None = None) -> str:
    return json.dumps(result_to_dict(result, target_role_id), indent=2, ensure_ascii=False)


def build_csv_report(result: AnalysisResult) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(
        [
            "rank",
            "role",
            "overall_match",
            "skill_coverage",
            "text_similarity",
            "matched_skills",
            "missing_skills",
            "core_gaps",
        ]
    )
    for index, score in enumerate(result.role_scores, start=1):
        writer.writerow(
            [
                index,
                score.role.title,
                score.overall,
                score.coverage,
                score.similarity,
                "; ".join(score.matched_skills),
                "; ".join(score.missing_skills),
                "; ".join(score.core_gaps),
            ]
        )
    return buffer.getvalue()


def build_markdown_report(result: AnalysisResult, target_role_id: str | None = None) -> str:
    focus = _focus_score(result, target_role_id)
    generated = datetime.now().astimezone().strftime("%d %b %Y, %H:%M")

    lines: list[str] = [
        "# Resume Analysis Report",
        "",
        f"**File:** {_escape_markdown(result.filename)}  ",
        f"**Format:** {result.source_type}  ",
        f"**Word count:** {result.word_count}  ",
        f"**Generated:** {generated}  ",
        "",
        "## Snapshot",
        "",
        "| Metric | Result |",
        "| --- | --- |",
        f"| Skills recognised | {result.skill_count} |",
        f"| Strongest role | {_escape_markdown(result.best_match.role.title)} ({result.best_match.overall:.1f}/100) |",
        f"| Resume readiness | {result.readiness_score}/100 |",
        f"| Core gaps for strongest role | {_escape_markdown(', '.join(result.best_match.core_gaps) or 'None')} |",
        "",
        f"## Focus role: {_escape_markdown(focus.role.title)}",
        "",
        f"**Overall match: {focus.overall:.1f}/100**",
        "",
        f"- Weighted required-skill coverage: **{focus.coverage:.1f}%**",
        f"- TF-IDF text similarity (secondary signal): **{focus.similarity:.1f}%**",
        f"- Skills matched: {len(focus.matched)} of {len(focus.role.requirements)}",
        "",
        "### Skills you already show",
        "",
        _escape_markdown(", ".join(focus.matched_skills) or "No required skills detected yet."),
        "",
        "### Skills to build next",
        "",
    ]

    if focus.missing:
        for item in sorted(focus.missing, key=lambda req: (-req.weight, req.skill)):
            lines.append(f"- **{_escape_markdown(item.skill)}** ({item.priority})")
    else:
        lines.append("No missing required skills for this role in the curated dataset.")

    if focus.role.learning_roadmap:
        lines.extend(["", "### Suggested learning roadmap", ""])
        for step in focus.role.learning_roadmap:
            lines.append(f"- {_escape_markdown(step)}")

    lines.extend(
        [
            "",
            "## Full role ranking",
            "",
            "| Rank | Role | Overall match / coverage | Text similarity |",
            "| ---: | --- | ---: | ---: |",
        ]
    )
    for index, score in enumerate(result.role_scores, start=1):
        lines.append(
            f"| {index} | {_escape_markdown(score.role.title)} | {score.overall:.1f} | "
            f"{score.similarity:.1f}% |"
        )

    lines.extend(["", "## Skill profile", ""])
    by_category: dict[str, list[str]] = {}
    for hit in result.skills.values():
        by_category.setdefault(hit.skill.category, []).append(hit.skill.name)
    if by_category:
        for category in sorted(by_category):
            lines.append(f"- **{category}:** {_escape_markdown(', '.join(sorted(by_category[category])))}")
    else:
        lines.append("No dictionary skills were detected.")

    lines.extend(
        [
            "",
            "## Resume readiness",
            "",
            "| Check | Status | Detail |",
            "| --- | --- | --- |",
        ]
    )
    for check in result.checks:
        status = "Pass" if check.status == "pass" else "Improve"
        lines.append(
            f"| {_escape_markdown(check.label)} | {status} | {_escape_markdown(check.detail)} |"
        )

    lines.extend(
        [
            "",
            "---",
            "",
            "> Scores are decision-support indicators based on a curated dataset. "
            "They are not guarantees of job suitability or automated hiring decisions.",
            "",
            "Generated by SkillScope AI.",
        ]
    )
    return "\n".join(lines) + "\n"
