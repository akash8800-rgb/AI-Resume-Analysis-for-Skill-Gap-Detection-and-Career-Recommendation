"""Skill-focused role ranking using weighted coverage and TF-IDF similarity.

The ranking compares the canonical skills detected in a resume with the
canonical skills required by each curated role. Weighted skill coverage
determines the overall match score; TF-IDF similarity breaks ties.
"""

from __future__ import annotations

import json
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .models import Role, RoleRequirement, RoleScore, SkillHit
from .skills import SkillDictionary


def load_roles(path: str | Path, dictionary: SkillDictionary) -> list[Role]:
    """Load and validate the curated role dataset."""

    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    roles: list[Role] = []
    seen_ids: set[str] = set()

    for item in payload["roles"]:
        role_id = item["id"]
        if role_id in seen_ids:
            raise ValueError(f"Duplicate role id: {role_id}")
        seen_ids.add(role_id)

        requirements: list[RoleRequirement] = []
        used: set[str] = set()

        for requirement in item["requirements"]:
            skill_name = requirement["skill"]
            weight = int(requirement["weight"])

            if skill_name not in dictionary.by_name:
                raise ValueError(
                    f"Role '{role_id}' references unknown skill '{skill_name}'."
                )
            if weight not in (1, 2, 3):
                raise ValueError(
                    f"Role '{role_id}' uses invalid weight {weight} for '{skill_name}'."
                )
            if skill_name in used:
                raise ValueError(
                    f"Role '{role_id}' repeats skill '{skill_name}'."
                )

            used.add(skill_name)
            requirements.append(
                RoleRequirement(skill=skill_name, weight=weight)
            )

        roles.append(
            Role(
                id=role_id,
                title=item["title"],
                summary=item["summary"],
                requirements=tuple(requirements),
                learning_roadmap=tuple(item.get("learning_roadmap", [])),
            )
        )

    if not roles:
        raise ValueError("The role dataset is empty.")

    return roles


def _resume_skill_document(hits: dict[str, SkillHit]) -> str:
    """Represent the resume using detected canonical skill names only."""

    return "\0".join(sorted(hits.keys()))


def _role_skill_document(role: Role) -> str:
    """Represent a role using its required canonical skills and weights."""

    terms: list[str] = []
    for requirement in role.requirements:
        # Repeating a required skill preserves the dataset's 3/2/1 weighting.
        terms.extend([requirement.skill] * requirement.weight)
    return "\0".join(terms)


def _skill_tokens(document: str) -> list[str]:
    """Keep canonical skill names intact as TF-IDF features."""

    return document.split("\0") if document else []


def rank_roles(
    text: str,
    hits: dict[str, SkillHit],
    roles: list[Role],
    dictionary: SkillDictionary,
) -> list[RoleScore]:
    """Rank roles by weighted skill coverage, using TF-IDF as a tie-breaker."""
    del text, dictionary

    if not roles:
        return []

    resume_document = _resume_skill_document(hits)
    role_documents = [_role_skill_document(role) for role in roles]

    if not resume_document.strip():
        similarities = [0.0] * len(roles)
    else:
        matrix = TfidfVectorizer(analyzer=_skill_tokens).fit_transform(
            [resume_document, *role_documents]
        )
        similarities = [
            float(value)
            for value in cosine_similarity(
                matrix[0],
                matrix[1:],
            ).flatten()
        ]

    scores: list[RoleScore] = []
    for role, raw_similarity in zip(roles, similarities):
        matched = tuple(
            requirement
            for requirement in role.requirements
            if requirement.skill in hits
        )
        missing = tuple(
            requirement
            for requirement in role.requirements
            if requirement.skill not in hits
        )
        total_weight = sum(requirement.weight for requirement in role.requirements)
        matched_weight = sum(requirement.weight for requirement in matched)
        coverage = (
            matched_weight / total_weight * 100.0
            if total_weight
            else 0.0
        )
        similarity = max(0.0, min(1.0, raw_similarity)) * 100.0
        scores.append(
            RoleScore(
                role=role,
                coverage=coverage,
                similarity=similarity,
                overall=coverage,
                matched=matched,
                missing=missing,
            )
        )

    return sorted(
        scores,
        key=lambda score: (
            -score.overall,
            -score.similarity,
            score.role.title.lower(),
        ),
    )