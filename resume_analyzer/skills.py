"""Dictionary-based skill extraction with alias normalisation."""

from __future__ import annotations

import json
import re
from pathlib import Path

from .models import Skill, SkillHit
from .text_utils import context_snippet, matching_text

_WORD_START = r"(?<![A-Za-z0-9_])"
_WORD_END = r"(?![A-Za-z0-9_])"


def _flexible_term(term: str) -> str:
    """Build a tolerant regex fragment for spaces, hyphens, dots, and slashes."""

    escaped = re.escape(term.strip())
    # Replace hyphens before spaces so the character class inserted for a
    # space is not itself rewritten.
    escaped = escaped.replace(r"\-", r"[\s\-]?")
    escaped = escaped.replace(r"\ ", r"[\s\-]+")
    escaped = escaped.replace(r"\.", r"\.?")
    escaped = escaped.replace("/", r"\s*/\s*")
    return escaped


def _compile_skill(skill: Skill) -> re.Pattern[str]:
    if skill.pattern:
        return re.compile(skill.pattern, re.IGNORECASE)

    terms = sorted({skill.name, *skill.aliases}, key=len, reverse=True)
    alternatives = "|".join(_flexible_term(term) for term in terms)
    return re.compile(f"{_WORD_START}(?:{alternatives}){_WORD_END}", re.IGNORECASE)


class SkillDictionary:
    """A validated collection of canonical skills and their matchers."""

    def __init__(self, skills: list[Skill], categories: list[str]) -> None:
        self.skills = tuple(skills)
        self.categories = tuple(categories)
        self.by_name = {skill.name: skill for skill in self.skills}
        if len(self.by_name) != len(self.skills):
            raise ValueError("Skill dictionary contains duplicate canonical names.")

        unknown = {skill.category for skill in self.skills} - set(self.categories)
        if unknown:
            raise ValueError(f"Skills use unknown categories: {sorted(unknown)}")

        self._matchers = {skill.name: _compile_skill(skill) for skill in self.skills}

    @classmethod
    def load(cls, path: str | Path) -> "SkillDictionary":
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        skills = [
            Skill(
                name=item["name"],
                category=item["category"],
                aliases=tuple(item.get("aliases", [])),
                pattern=item.get("pattern"),
            )
            for item in payload["skills"]
        ]
        return cls(skills=skills, categories=payload["categories"])

    def extract(self, text: str) -> dict[str, SkillHit]:
        """Find every known skill in the resume and keep evidence for the UI."""

        searchable = matching_text(text)
        hits: dict[str, SkillHit] = {}

        for skill in self.skills:
            matches = list(self._matchers[skill.name].finditer(searchable))
            if not matches:
                continue

            terms: list[str] = []
            contexts: list[str] = []
            for match in matches:
                term = re.sub(r"\s+", " ", match.group(0)).strip()
                if term.lower() not in {item.lower() for item in terms}:
                    terms.append(term)
                if len(contexts) < 3:
                    snippet = context_snippet(searchable, match.start(), match.end())
                    if snippet not in contexts:
                        contexts.append(snippet)

            hits[skill.name] = SkillHit(
                skill=skill,
                count=len(matches),
                matched_terms=tuple(terms),
                contexts=tuple(contexts),
            )

        return hits
