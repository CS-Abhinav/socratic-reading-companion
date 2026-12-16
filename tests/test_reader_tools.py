import io
import zipfile

import pytest

from reader import sources, ui
from reader.llm import Citation, Reply, Segment, parse_companion
from reader.notebook import Mark, build_markdown
from reader.texts import Passage, load_builtin
from reader.ui import passage_html
from reader.verify import check_citation, locate

# ---------------------------------------------------------------- locate

PASSAGE = "“I don’t agree with you,” said their host. If one may judge _a priori_,\nthe death penalty"


def test_locate_maps_back_to_original_text():
    start, end = locate(PASSAGE, "I don't agree with you")
    assert PASSAGE[start:end] == "I don’t agree with you"


def test_locate_across_line_break_and_italics():
    start, end = locate(PASSAGE, "judge a priori, the death")
    assert PASSAGE[start:end] == "judge _a priori_,\nthe death"


def test_locate_missing_or_empty():
    assert locate(PASSAGE, "not in here") is None
    assert locate(PASSAGE, "   ") is None


# ---------------------------------------------------------------- rendering

def test_passage_html_marks_and_escapes():
    p = Passage("P1", "Bread & <butter> here.\n\nSecond para.")
    html = passage_html(p, marks=[Mark("P1", 0, 5, "Bread"), Mark("P1", 24, 30, "Second", "underline")])
    assert '<mark class="hl">Bread</mark>' in html
    assert '<mark class="ul">Second</mark>' in html
    assert "&amp; &lt;butter&gt;" in html
    assert html.count("<p>") == 2


def test_mark_across_paragraph_break_stays_valid():
    p = Passage("P1", "One.\n\nTwo.")
    html = passage_html(p, marks=[Mark("P1", 0, len(p.text), p.text)])
    assert html.count("<mark") == html.count("</mark>") == 2


# ---------------------------------------------------------------- sources

LONG = " ".join(["word"] * 80)


def make_docx(paragraphs):
    w = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
    body = "".join(f"<w:p><w:r><w:t>{p}</w:t></w:r></w:p>" for p in paragraphs)
    xml = f'<?xml version="1.0"?><w:document xmlns:w="{w}"><w:body>{body}</w:body></w:document>'
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("word/document.xml", xml)
    return buf.getvalue()


def test_docx_upload():
    text = sources.from_upload("my_essay.docx", make_docx(["First paragraph. " + LONG, "Second."]))
    assert text.title == "my essay"
    assert text.passages[0].text.startswith("First paragraph.")
    assert "Second." in text.passages[-1].text


def test_txt_upload_and_bad_type():
    assert sources.from_upload("a.txt", LONG.encode()).passages
    with pytest.raises(sources.SourceError):
        sources.from_upload("a.pdf", b"%PDF")
    with pytest.raises(sources.SourceError):
        sources.from_upload("a.docx", b"not a zip")


def test_length_limits():
    with pytest.raises(sources.SourceError, match="under 50"):
        sources.from_paste("too short")
    with pytest.raises(sources.SourceError, match="limit"):
        sources.from_paste("w " * (sources.MAX_WORDS + 1))


def test_strip_gutenberg():
    raw = ("Title: A Story\nAuthor: Someone\n\n*** START OF THE PROJECT GUTENBERG EBOOK X ***\n"
           "Body text.\n*** END OF THE PROJECT GUTENBERG EBOOK X ***\nLicence")
    assert sources.strip_gutenberg(raw) == ("Body text.", "A Story", "Someone")


def test_gutenberg_rejects_non_numbers():
    with pytest.raises(sources.SourceError):
        sources.from_gutenberg("gift of the magi")


# ---------------------------------------------------------------- notebook

def test_notebook_markdown():
    text = load_builtin("gift_of_the_magi")
    reply = parse_companion('{"segments": [{"label": "context", "content": "Written in 1905.", '
                            '"citations": []}], "question": "Why pennies?"}')
    md = build_markdown(text, [Mark("P2", 0, 5, "There"), Mark("P1", 0, 3, "One")],
                        [("user", "hello"), ("assistant", reply)])
    assert md.startswith("# Notes on *The Gift of the Magi*")
    assert md.index("(P1)") < md.index("(P2)")  # marks in reading order
    assert "**Context.** Written in 1905." in md
    assert "*Why pennies?*" in md


def test_reply_citations_link_to_passages_only_when_asked():
    text = load_builtin("the_bet")
    real = " ".join(text.passages[1].text.split()[:6])  # a real quote from P2
    reply = Reply(raw="", segments=[Segment("text_says", "c", [Citation("P2", real), Citation("P5", real)])])
    checks = [check_citation(text, c.passage_id, c.quote) for c in reply.citations]

    linked = ui.reply_html(reply, checks, links=True)
    assert 'href="#P2"' in linked  # verified: links to the cited passage
    assert linked.count('href="#P2"') == 2  # wrong passage: "found in P2" links to where it really is
    assert "href" not in ui.reply_html(reply, checks)  # study view: no links
