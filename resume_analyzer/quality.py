"""Heuristic resume-readiness checks shown alongside the skill analysis."""

from __future__ import annotations

import re

from .models import ResumeCheck
from .text_utils import word_count

_EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_PHONE = re.compile(r"(?<!\d)\+?\d[\d\s().-]{7,}\d(?!\d)")
_PROFILE = re.compile(
    r"linkedin\.com|github\.com|gitlab\.com|behance\.net|dribbble\.com|portfolio",
    re.IGNORECASE,
)
_SECTIONS = {
    "Skills section": (r"(?im)^\s*(?:technical\s+|core\s+)?skills?\b|skills?\s*[:\-]", "Add a clearly labelled Skills section."),
    "Experience or internship": (
        r"(?im)^\s*(?:work\s+|professional\s+)?experience\b|^\s*internships?\b",
        "Add an Experience or Internship section with your responsibilities.",
    ),
    "Projects section": (r"(?im)^\s*(?:academic\s+|personal\s+)?projects?\b", "Add 2-3 projects with outcomes and technologies."),
    "Education section": (r"(?im)^\s*education\b", "Add an Education section with degree, institution, and year."),
}
_QUANTIFIED = re.compile(
    r"\b\d+(?:\.\d+)?\s*(?:%|percent|x|hours?|days?|weeks?|users?|rows?|records?|students?|teams?|dashboards?|reports?|projects?)\b"
    r"|[$₹€]\s?\d",
    re.IGNORECASE,
)
_ACTION_VERBS = {
    "led", "built", "designed", "developed", "created", "improved", "automated",
    "implemented", "analyzed", "analysed", "reduced", "increased", "delivered",
    "launched", "collaborated", "optimized", "optimised", "migrated", "presented",
}


def _find_phone(text: str) -> str | None:
    """Return the first candidate with at least ten digits."""

    for match in _PHONE.finditer(text):
        digits = re.sub(r"\D", "", match.group(0))
        if 10 <= len(digits) <= 15:
            return match.group(0).strip()
    return None


def evaluate_resume(text: str) -> list[ResumeCheck]:
    """Return transparent, rule-based checks. No score is a hiring decision."""

    checks: list[ResumeCheck] = []

    email = _EMAIL.search(text)
    checks.append(
        ResumeCheck(
            label="Email address",
            status="pass" if email else "warn",
            detail="Professional contact email found." if email else "No email address detected.",
            tip="Keep a professional email at the top of page one.",
        )
    )

    phone = _find_phone(text)
    checks.append(
        ResumeCheck(
            label="Phone number",
            status="pass" if phone else "warn",
            detail=f"Phone number found: {phone}." if phone else "No phone number detected.",
            tip="Add a phone number in international format, for example +91 98765 43210.",
        )
    )

    profile = _PROFILE.search(text)
    checks.append(
        ResumeCheck(
            label="Professional link",
            status="pass" if profile else "warn",
            detail="LinkedIn, GitHub, or portfolio link found." if profile else "No professional link detected.",
            tip="Add a LinkedIn or GitHub link so recruiters can verify your work.",
        )
    )

    for label, (pattern, tip) in _SECTIONS.items():
        found = bool(re.search(pattern, text))
        checks.append(
            ResumeCheck(
                label=label,
                status="pass" if found else "warn",
                detail="Section detected." if found else "Section not detected.",
                tip=tip,
            )
        )

    quantified = bool(_QUANTIFIED.search(text))
    checks.append(
        ResumeCheck(
            label="Quantified impact",
            status="pass" if quantified else "warn",
            detail="At least one measurable result found." if quantified else "No measurable results detected.",
            tip="Quantify outcomes, for example 'reduced reporting time by 40%'.",
        )
    )

    words = set(re.findall(r"[A-Za-z]+", text.lower()))
    verbs = sorted(words & _ACTION_VERBS)
    checks.append(
        ResumeCheck(
            label="Action verbs",
            status="pass" if verbs else "warn",
            detail=f"Action verbs found: {', '.join(verbs[:5])}." if verbs else "No strong action verbs detected.",
            tip="Start bullet points with verbs such as built, automated, or improved.",
        )
    )

    count = word_count(text)
    length_ok = 150 <= count <= 900
    checks.append(
        ResumeCheck(
            label="Resume length",
            status="pass" if length_ok else "warn",
            detail=f"{count} words. A focused one-page student resume usually fits this range." if length_ok else f"{count} words.",
            tip="Aim for 150-900 words: detailed enough to show impact, short enough to scan.",
        )
    )

    return checks
