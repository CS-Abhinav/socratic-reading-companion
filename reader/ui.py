"""HTML and CSS for the reading pane and the companion's replies.

Streamlit draws the page; these helpers only turn our data into small pieces
of HTML so the text can look like a printed page. All user and model text is
escaped before it goes into HTML.
"""

from __future__ import annotations

import html
import re

from reader.llm import Reply
from reader.notebook import Mark
from reader.prompts import LABEL_NAMES
from reader.texts import Passage

APP_NAME = "Marginalia"

TEXT_SIZES = {"S": "0.95rem", "M": "1.05rem", "L": "1.2rem"}

ITALICS = re.compile(r"_([^_]+)_")  # Gutenberg marks italics as _word_

FAIL_REASON = {
    "wrong_passage": "found in {found_in}, not here",
    "not_found": "not in the text",
    "unknown_passage": "no such passage",
}

CSS = """
<style>
:root {
  --ink: #1f1d1a; --muted: #6b665e; --paper: #fbf9f5; --rule: #e6e1d8;
  --says: #2f6f4f; --says-bg: #e7f2ec;
  --interp: #2d5a8a; --interp-bg: #e6eef7;
  --ctx: #6a4a8c; --ctx-bg: #efe8f6;
  --spec: #8a5a14; --spec-bg: #f7eedd;
  --bad: #a3322a;
  --text-size: %(text_size)s;
}
.block-container { padding-top: 1.6rem; max-width: 1400px; }
h1.app-title { font-family: "Iowan Old Style", Charter, Georgia, serif; font-weight: 600;
  font-size: 1.9rem; margin: 0 0 .1rem; color: var(--ink); letter-spacing: .01em; }
p.app-sub { color: var(--muted); margin: 0 0 1rem; font-size: .95rem; }
.story-head { font-family: "Iowan Old Style", Charter, Georgia, serif; margin: .2rem 0 .6rem; }
.story-head .t { font-size: 1.35rem; font-weight: 600; color: var(--ink); }
.story-head .a { color: var(--muted); font-size: .9rem; }
.passage { display: grid; grid-template-columns: 2.6rem 1fr; gap: .4rem; padding: .55rem .6rem;
  border-radius: 6px; }
.passage.cited { background: #fff6d6; box-shadow: inset 3px 0 0 #e0b323; }
.passage .pid { font: 600 .72rem/1.9 ui-monospace, Menlo, monospace; color: var(--muted); }
.passage .pt { font-family: "Iowan Old Style", Charter, Georgia, serif; font-size: var(--text-size);
  line-height: 1.65; color: var(--ink); }
.passage .pt p { margin: 0 0 .5rem; }
.passage mark.hl { background: #fde9a8; color: inherit; padding: 0 .05em; border-radius: 2px; }
.passage mark.ul { background: none; color: inherit; text-decoration: underline;
  text-decoration-color: #c08a2b; text-decoration-thickness: 2px; text-underline-offset: 3px; }
.seg { margin: 0 0 .7rem; }
.chip { display: inline-block; font: 600 .68rem/1 system-ui, sans-serif; letter-spacing: .04em;
  text-transform: uppercase; padding: .3rem .45rem; border-radius: 4px; margin-right: .4rem; }
.chip.text_says { color: var(--says); background: var(--says-bg); }
.chip.interpretation { color: var(--interp); background: var(--interp-bg); }
.chip.context { color: var(--ctx); background: var(--ctx-bg); }
.chip.speculation { color: var(--spec); background: var(--spec-bg); }
.cite { display: block; margin: .35rem 0 0 .2rem; padding-left: .7rem; border-left: 2px solid var(--rule);
  font-family: "Iowan Old Style", Charter, Georgia, serif; font-size: .93rem; color: #3b3832; }
.cite .ref { font: 600 .7rem ui-monospace, Menlo, monospace; color: var(--says); margin-right: .35rem; }
.cite a, .cite a:visited { color: inherit; text-decoration: underline dotted; }
.passage { scroll-margin-top: 4rem; }
.passage:target { background: #fde9a8; transition: background .4s; }
.cite.fail { border-left-color: var(--bad); }
.cite.fail .ref { color: var(--bad); }
.cite .why { font: .72rem system-ui, sans-serif; color: var(--bad); margin-left: .3rem; }
.question { margin-top: .4rem; padding: .6rem .75rem; border-radius: 6px; background: var(--paper);
  border: 1px solid var(--rule); font-style: italic; }
.vstat { font: .75rem system-ui, sans-serif; color: var(--muted); margin-top: .45rem; }
.pending { font-family: "Iowan Old Style", Charter, Georgia, serif; font-size: .92rem; color: #3b3832;
  border-left: 2px solid #e0b323; padding: .2rem 0 .2rem .6rem; margin: .2rem 0; }
.pending .ref { font: 600 .7rem ui-monospace, Menlo, monospace; color: var(--muted); margin-right: .35rem; }
/* passage menu button: small and quiet until hovered */
[data-testid="stPopover"] button { border: none; background: transparent; color: var(--muted);
  padding: .1rem .3rem; min-height: 0; }
[data-testid="stPopover"] button:hover { color: var(--ink); background: #f1ede5; }
</style>
"""


def css(text_size: str = "M") -> str:
    return CSS % {"text_size": TEXT_SIZES.get(text_size, TEXT_SIZES["M"])}


def _mark_html(text: str, marks: list[Mark]) -> str:
    """Escape `text` and wrap each marked span in <mark>. Overlapping marks
    are skipped rather than nested, to keep the HTML simple."""
    out, pos = [], 0
    for m in sorted(marks, key=lambda m: m.start):
        if m.start < pos:
            continue
        cls = "ul" if m.kind == "underline" else "hl"
        inner = html.escape(text[m.start:m.end])
        # A mark can't cross a paragraph break, so close and reopen it there.
        inner = inner.replace("\n\n", f'</mark>\n\n<mark class="{cls}">')
        out += [html.escape(text[pos:m.start]), f'<mark class="{cls}">{inner}</mark>']
        pos = m.end
    out.append(html.escape(text[pos:]))
    return "".join(out)


def passage_html(p: Passage, cited: bool = False, marks: list[Mark] | None = None) -> str:
    body = ITALICS.sub(r"<em>\1</em>", _mark_html(p.text, marks or []))
    paras = "".join(f"<p>{par}</p>" for par in body.split("\n\n"))
    cls = "passage cited" if cited else "passage"
    return f'<div class="{cls}" id="{p.id}"><div class="pid">{p.id}</div><div class="pt">{paras}</div></div>'


def _link(passage_id: str, label: str, links: bool) -> str:
    """`label` as a link that scrolls the reading pane to the passage (passages have id="P7")."""
    if not links:
        return label
    return f'<a href="#{html.escape(passage_id.strip().upper())}" target="_self">{label}</a>'


def reply_html(reply: Reply, checks, links: bool = False) -> str:
    """A companion reply: labelled segments, their quotes with ✓/✗, the question.
    links=True makes each passage ID a link to that passage (reader view only;
    the study view stays as participants saw it)."""
    out, i = [], 0
    for seg in reply.segments or []:
        parts = [f'<div class="seg"><span class="chip {seg.label}">{LABEL_NAMES.get(seg.label, seg.label)}</span>'
                 f"{html.escape(seg.content)}"]
        for c in seg.citations:
            r = checks[i]
            i += 1
            quote = html.escape(c.quote)
            if r.ok:
                ref = _link(c.passage_id, f"{html.escape(c.passage_id)} ✓", links)
                parts.append(f'<span class="cite"><span class="ref">{ref}</span>“{quote}”</span>')
            else:
                ref = html.escape(c.passage_id) + " ✗"
                if r.status == "not_found":
                    ref = _link(c.passage_id, ref, links)
                why = FAIL_REASON[r.status].format(found_in=r.found_in)
                if r.found_in:  # wrong passage: link to where the quote really is
                    why = _link(r.found_in, why, links)
                parts.append(f'<span class="cite fail"><span class="ref">{ref}</span>'
                             f'“{quote}”<span class="why">{why}</span></span>')
        parts.append("</div>")
        out.append("".join(parts))
    if reply.question:
        out.append(f'<div class="question">{html.escape(reply.question)}</div>')
    if checks:
        n_ok = sum(r.ok for r in checks)
        out.append(f'<div class="vstat">{n_ok} of {len(checks)} citations verified against the text</div>')
    return "".join(out)


def pending_html(passage_id: str, quote: str | None) -> str:
    shown = f"“{html.escape(quote)}”" if quote else "the whole passage"
    return f'<div class="pending"><span class="ref">{html.escape(passage_id)}</span>{shown}</div>'


def story_head_html(title: str, author: str, year: int, n_passages: int) -> str:
    byline = " · ".join(x for x in (author, str(year) if year else "", f"{n_passages} passages") if x)
    return (f'<div class="story-head"><div class="t">{html.escape(title)}</div>'
            f'<div class="a">{html.escape(byline)}</div></div>')
