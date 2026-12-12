"""Reading notes: the reader's marks and the conversation as one Markdown file."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from reader.llm import Reply
from reader.prompts import LABEL_NAMES
from reader.texts import Text


@dataclass
class Mark:
    """A passage of the text the reader highlighted or underlined."""
    passage_id: str
    start: int  # character positions in the passage text
    end: int
    quote: str  # the passage text between start and end
    kind: str = "highlight"  # or "underline"


def passage_number(passage_id: str) -> int:
    return int(passage_id.lstrip("Pp") or 0)


def reply_to_markdown(reply: Reply) -> str:
    if reply.segments is None:
        return reply.raw
    lines = []
    for seg in reply.segments:
        lines.append(f"**{LABEL_NAMES.get(seg.label, seg.label)}.** {seg.content}")
        for c in seg.citations:
            lines.append(f"> “{c.quote}” ({c.passage_id})")
        lines.append("")
    if reply.question:
        lines.append(f"*{reply.question}*")
    return "\n".join(lines).strip()


def build_markdown(text: Text, marks: list[Mark], turns: list[tuple[str, object]]) -> str:
    """turns: [(role, content)], where content is a str (reader) or a Reply."""
    byline = ", ".join(str(x) for x in (text.author, text.year or "") if x)
    out = [f"# Notes on *{text.title}*", ""]
    if byline:
        out += [byline, ""]
    out += [f"Read with Marginalia, {date.today():%d %B %Y}.", ""]

    if marks:
        out += ["## Marked passages", ""]
        for m in sorted(marks, key=lambda m: (passage_number(m.passage_id), m.start)):
            note = " *(underlined)*" if m.kind == "underline" else ""
            out += [f"- “{m.quote}” ({m.passage_id}){note}"]
        out.append("")

    if turns:
        out += ["## Conversation", ""]
        for role, content in turns:
            if role == "user":
                out += [f"**You:** {content}", ""]
            elif isinstance(content, Reply):
                out += ["**Marginalia:**", "", reply_to_markdown(content), ""]
    return "\n".join(out).rstrip() + "\n"
