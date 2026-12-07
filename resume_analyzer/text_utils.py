"""Text cleanup helpers used by extraction and matching."""

from __future__ import annotations

import re
import unicodedata

_INVISIBLE = dict.fromkeys(map(ord, "\u200b\u200c\u200d\ufeff"), None)
_DASHES = str.maketrans({"\u2010": "-", "\u2011": "-", "\u2012": "-", "\u2013": "-", "\u2014": "-", "\u2212": "-"})
_CONTROL_EXCEPT_WHITESPACE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_MULTI_SPACE = re.compile(r"[ \t\f\v]+")
_MULTI_NEWLINE = re.compile(r"\n{3,}")


def normalize_text(text: str) -> str:
    """Normalise unicode and whitespace without destroying layout markers."""

    text = unicodedata.normalize("NFKC", text or "")
    text = text.translate(_INVISIBLE).translate(_DASHES)
    text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\xa0", " ")
    text = _CONTROL_EXCEPT_WHITESPACE.sub(" ", text)
    text = _MULTI_SPACE.sub(" ", text)
    text = _MULTI_NEWLINE.sub("\n\n", text)
    return text.strip()


def matching_text(text: str) -> str:
    """Flatten the document while keeping line breaks as explicit separators.

    The ``|`` separator lets skills that are written on their own line (for
    example a lone ``R`` in a skills list) be recognised reliably.
    """

    normalized = normalize_text(text)
    normalized = re.sub(r"\s*\n+\s*", " | ", normalized)
    return re.sub(r"[ \t]+", " ", normalized).strip()


def word_count(text: str) -> int:
    return len(re.findall(r"[A-Za-z0-9][A-Za-z0-9'+#./-]*", text or ""))


def context_snippet(text: str, start: int, end: int, radius: int = 70) -> str:
    """Return a readable excerpt around a match."""

    left = max(0, start - radius)
    right = min(len(text), end + radius)
    snippet = re.sub(r"\s+", " ", text[left:right]).strip()
    if left > 0:
        snippet = "..." + snippet
    if right < len(text):
        snippet = snippet + "..."
    return snippet
