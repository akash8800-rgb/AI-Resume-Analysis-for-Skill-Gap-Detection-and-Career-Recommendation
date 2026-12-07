"""Data models shared across the resume analysis engine."""

from __future__ import annotations

from dataclasses import dataclass, field


PRIORITY_LABELS = {3: "Core", 2: "Important", 1: "Supporting"}


@dataclass(frozen=True)
class Skill:
    """A canonical skill and the aliases used to recognise it."""

    name: str
    category: str
    aliases: tuple[str, ...] = ()
    pattern: str | None = None


@dataclass(frozen=True)
class SkillHit:
    """Evidence that a skill appears in a resume."""

    skill: Skill
    count: int
    matched_terms: tuple[str, ...]
    contexts: tuple[str, ...]


@dataclass(frozen=True)
class RoleRequirement:
    """A skill required by a role, with an importance weight."""

    skill: str
    weight: int

    @property
    def priority(self) -> str:
        return PRIORITY_LABELS.get(self.weight, "Supporting")


@dataclass(frozen=True)
class Role:
    """A curated career role profile with a practical learning roadmap."""

    id: str
    title: str
    summary: str
    requirements: tuple[RoleRequirement, ...]
    learning_roadmap: tuple[str, ...] = ()


@dataclass(frozen=True)
class RoleScore:
    """Explainable match result for one role."""

    role: Role
    coverage: float
    similarity: float
    overall: float
    matched: tuple[RoleRequirement, ...]
    missing: tuple[RoleRequirement, ...]

    @property
    def matched_skills(self) -> tuple[str, ...]:
        return tuple(item.skill for item in self.matched)

    @property
    def missing_skills(self) -> tuple[str, ...]:
        return tuple(item.skill for item in self.missing)

    @property
    def core_gaps(self) -> tuple[str, ...]:
        return tuple(item.skill for item in self.missing if item.weight == 3)


@dataclass(frozen=True)
class ResumeCheck:
    """One heuristic resume-readiness check."""

    label: str
    status: str
    detail: str
    tip: str


@dataclass
class AnalysisResult:
    """Complete output of one resume analysis run."""

    filename: str
    source_type: str
    text: str
    word_count: int
    skills: dict[str, SkillHit]
    role_scores: list[RoleScore]
    checks: list[ResumeCheck]
    page_count: int | None = None
    warnings: list[str] = field(default_factory=list)

    @property
    def best_match(self) -> RoleScore:
        return self.role_scores[0]

    @property
    def readiness_score(self) -> int:
        if not self.checks:
            return 0
        passed = sum(1 for check in self.checks if check.status == "pass")
        return round(passed / len(self.checks) * 100)

    @property
    def skill_count(self) -> int:
        return len(self.skills)

    @property
    def core_gap_count(self) -> int:
        return len(self.best_match.core_gaps)

    def score_for(self, role_id: str) -> RoleScore | None:
        return next((score for score in self.role_scores if score.role.id == role_id), None)
