"""SkillScope AI: resume skill profiling, gap analysis, and role matching."""

from __future__ import annotations

from pathlib import Path

from .analyzer import analyze_resume
from .extractor import ResumeExtractionError, extract_resume
from .matcher import load_roles
from .models import AnalysisResult, Role, Skill, SkillHit
from .skills import SkillDictionary

__all__ = [
    "AnalysisResult",
    "Role",
    "Skill",
    "SkillDictionary",
    "SkillHit",
    "ResumeExtractionError",
    "analyze_resume",
    "extract_resume",
    "load_dictionary",
    "load_resources",
    "load_roles",
]

__version__ = "1.0.0"
DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def load_dictionary(path: str | Path | None = None) -> SkillDictionary:
    return SkillDictionary.load(path or DATA_DIR / "skills.json")


def load_resources(path: str | Path | None = None) -> tuple[SkillDictionary, list[Role]]:
    data_dir = Path(path) if path else DATA_DIR
    dictionary = load_dictionary(data_dir / "skills.json")
    roles = load_roles(data_dir / "roles.json", dictionary)
    return dictionary, roles
