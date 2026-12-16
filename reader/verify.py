"""Citation verification.

For every quote the model cites, check by string match that it really appears
in the passage it names. Matching is exact after a light normalisation that
only removes differences a reader would not count as misquoting:

- quotation marks and apostrophes of any style (‘ ’ “ ” ' ") are ignored
- en/em dashes vs. hyphens
- runs of whitespace and line breaks
- letter case
- underscores (Gutenberg's italics markers, e.g. _a priori_)
- leading/trailing punctuation around the quote

Ignoring quotation marks was added on 16 Dec 2026, after the first citation
check: 4 of 45 quotes matched the story word for word but used ‘…’ where the
text has “…”. The original rule only made curly and straight marks equal;
pass strict=True to use it, so results under both rules can be reported.

Anything else (a changed word, a paraphrase, an ellipsis joining two pieces)
fails. Outcomes:

  verified        quote found in the cited passage
  wrong_passage   quote found, but in a different passage
  not_found       quote not found anywhere in the text (paraphrase or invention)
  unknown_passage cited passage ID does not exist
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from reader.texts import Text

VERIFIED = "verified"
WRONG_PASSAGE = "wrong_passage"
NOT_FOUND = "not_found"
UNKNOWN_PASSAGE = "unknown_passage"

_COMMON = {"–": "-", "—": "-", "−": "-", "\u00a0": " ", "_": ""}
_QUOTE_MARKS = "‘’‚‛“”„'\""
# Current rule: quotation marks and apostrophes are dropped entirely.
_TRANSLATE = str.maketrans({**_COMMON, **{q: "" for q in _QUOTE_MARKS}})
# Original (strict) rule: curly marks become straight ones but still count.
_TRANSLATE_STRICT = str.maketrans({
    **_COMMON,
    "‘": "'", "’": "'", "‚": "'", "‛": "'",
    "“": '"', "”": '"', "„": '"',
})


def normalise(s: str, strict: bool = False) -> str:
    s = s.translate(_TRANSLATE_STRICT if strict else _TRANSLATE).lower()
    s = re.sub(r"\s+", " ", s).strip()
    # Trim punctuation and quote marks at the edges: the model often wraps a
    # quote in quotation marks or ends it with a full stop the passage
    # continues past.
    return s.strip(" \"'.,;:!?")


def locate(passage: str, quote: str) -> tuple[int, int] | None:
    """Where `quote` sits in `passage`, as (start, end) character positions in
    the original passage, matching the same way as check_citation. Used to
    highlight a reader's quote. None if it isn't there.

    We normalise the passage one character at a time and remember which
    original character each normalised character came from, so a match in the
    normalised text can be mapped back.
    """
    q = normalise(quote)
    if not q:
        return None
    chars: list[str] = []
    origin: list[int] = []  # origin[k] = index in `passage` of normalised char k
    for i, ch in enumerate(passage):
        ch = ch.translate(_TRANSLATE).lower()
        if not ch:  # removed, e.g. "_"
            continue
        if ch.isspace():
            if not chars or chars[-1] == " ":
                continue  # collapse runs of whitespace
            ch = " "
        chars.append(ch)
        origin.append(i)
    k = "".join(chars).find(q)
    if k < 0:
        return None
    return origin[k], origin[k + len(q) - 1] + 1


@dataclass
class CheckResult:
    passage_id: str
    quote: str
    status: str
    found_in: str | None = None  # for wrong_passage: where it actually is

    @property
    def ok(self) -> bool:
        return self.status == VERIFIED


def check_citation(text: Text, passage_id: str, quote: str, strict: bool = False) -> CheckResult:
    """strict=True uses the original rule, where quotation marks must match too."""
    pid = passage_id.strip().upper()
    if not pid.startswith("P"):
        pid = f"P{pid}"
    q = normalise(quote, strict)

    passage = text.passage(pid)
    if passage is None:
        return CheckResult(passage_id, quote, UNKNOWN_PASSAGE)
    if q and q in normalise(passage.text, strict):
        return CheckResult(passage_id, quote, VERIFIED)
    if q:
        for other in text.passages:
            if q in normalise(other.text, strict):
                return CheckResult(passage_id, quote, WRONG_PASSAGE, found_in=other.id)
    return CheckResult(passage_id, quote, NOT_FOUND)


def verification_rate(results: list[CheckResult]) -> float | None:
    """Share of citations verified, or None if there were no citations."""
    if not results:
        return None
    return sum(r.ok for r in results) / len(results)
