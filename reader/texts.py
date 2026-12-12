"""Loading texts and splitting them into numbered passages.

A passage is the unit the model cites ("P7") and the unit the reader sees in
the side panel, so it should be big enough to hold a thought and small enough
to scan. We start from paragraphs and merge short ones (a line of dialogue,
a section number) into the next until a passage reaches `min_chars`.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

TEXTS_DIR = Path(__file__).resolve().parent.parent / "data" / "texts"


@dataclass(frozen=True)
class Passage:
    id: str  # "P1", "P2", ...
    text: str


@dataclass(frozen=True)
class Text:
    id: str
    title: str
    author: str
    year: int
    source: str
    passages: tuple[Passage, ...]

    def passage(self, passage_id: str) -> Passage | None:
        for p in self.passages:
            if p.id == passage_id:
                return p
        return None


# Built-in stories. The text files are produced by scripts/prepare_texts.py.
BUILTIN = {
    "the_bet": {
        "title": "The Bet",
        "author": "Anton Chekhov (tr. Constance Garnett)",
        "year": 1889,
        "source": "Project Gutenberg #1732",
    },
    "gift_of_the_magi": {
        "title": "The Gift of the Magi",
        "author": "O. Henry",
        "year": 1905,
        "source": "Project Gutenberg #7256",
    },
}


def paragraphs(raw: str) -> list[str]:
    """Split on blank lines and unwrap the hard line breaks inside each paragraph."""
    raw = raw.replace("\r\n", "\n")
    blocks = re.split(r"\n\s*\n", raw)
    result = []
    for block in blocks:
        text = " ".join(line.strip() for line in block.split("\n"))
        text = re.sub(r"\s+", " ", text).strip()
        if text:
            result.append(text)
    return result


def split_into_passages(raw: str, min_chars: int = 350) -> tuple[Passage, ...]:
    """Group paragraphs into passages of at least `min_chars` characters.

    Paragraphs are never cut in half, so a quote that sits inside one
    paragraph always sits inside one passage. A short trailing remainder is
    attached to the previous passage rather than left on its own.
    """
    groups: list[list[str]] = []
    current: list[str] = []
    for para in paragraphs(raw):
        current.append(para)
        if sum(len(p) for p in current) >= min_chars:
            groups.append(current)
            current = []
    if current:
        if groups:
            groups[-1].extend(current)
        else:
            groups.append(current)

    return tuple(
        Passage(id=f"P{i}", text="\n\n".join(group)) for i, group in enumerate(groups, start=1)
    )


def load_builtin(text_id: str) -> Text:
    meta = BUILTIN[text_id]
    raw = (TEXTS_DIR / f"{text_id}.txt").read_text(encoding="utf-8")
    return Text(id=text_id, passages=split_into_passages(raw), **meta)


def from_raw(raw: str, title: str = "Untitled", author: str = "Unknown") -> Text:
    """Build a Text from pasted text (Phase 2: bring your own text)."""
    slug = re.sub(r"[^a-z0-9]+", "_", title.lower()).strip("_") or "custom"
    return Text(id=slug, title=title, author=author, year=0, source="user-provided",
                passages=split_into_passages(raw))
