"""Bring your own text: pasted text, .txt and .docx files, and Project Gutenberg.

Everything here uses only the Python standard library:
- .docx is a zip file; the words are in word/document.xml.
- Gutenberg books are plain text at a fixed URL, wrapped in a licence header
  and footer that we cut off.

Texts are capped at MAX_WORDS: the whole text goes to the model on every turn,
so a full novel would be slow and expensive. For a long book, paste a chapter.
"""

from __future__ import annotations

import io
import re
import urllib.error
import urllib.request
import zipfile
from pathlib import Path
from xml.etree import ElementTree

from reader.texts import Text, from_raw

MAX_WORDS = 30_000
GUTENBERG_URL = "https://www.gutenberg.org/cache/epub/{id}/pg{id}.txt"


class SourceError(Exception):
    """A text we can't use, with a message fit to show the reader."""


def _check(raw: str) -> str:
    raw = raw.replace("\r\n", "\n").strip()
    words = len(raw.split())
    if words < 50:
        raise SourceError("That's under 50 words. Paste a longer passage.")
    if words > MAX_WORDS:
        raise SourceError(f"That's {words:,} words; the limit is {MAX_WORDS:,}. "
                          "Try one chapter or story at a time.")
    return raw


def from_paste(raw: str, title: str = "") -> Text:
    return from_raw(_check(raw), title=title.strip() or "Pasted text", author="")


def from_upload(name: str, data: bytes) -> Text:
    """A file from st.file_uploader: its name and bytes."""
    title = Path(name).stem.replace("_", " ").replace("-", " ").strip() or "Uploaded text"
    suffix = Path(name).suffix.lower()
    if suffix == ".txt":
        raw = data.decode("utf-8", errors="replace")
    elif suffix == ".docx":
        raw = docx_to_text(data)
    else:
        raise SourceError("Use a .txt or .docx file.")
    return from_raw(_check(raw), title=title, author="")


W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def docx_to_text(data: bytes) -> str:
    """Paragraph text from a .docx, one paragraph per blank-line-separated block."""
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            root = ElementTree.fromstring(z.read("word/document.xml"))
    except (zipfile.BadZipFile, KeyError, ElementTree.ParseError) as e:
        raise SourceError("Couldn't read that Word file.") from e

    paragraphs = []
    for p in root.iter(f"{W}p"):
        parts = []
        for node in p.iter():
            if node.tag == f"{W}t":
                parts.append(node.text or "")
            elif node.tag in (f"{W}tab", f"{W}br"):
                parts.append(" ")
        text = "".join(parts).strip()
        if text:
            paragraphs.append(text)
    return "\n\n".join(paragraphs)


def strip_gutenberg(raw: str) -> tuple[str, str, str]:
    """(body, title, author) from a Gutenberg plain-text file."""
    raw = raw.replace("\r\n", "\n")
    title = re.search(r"^Title:\s*(.+)$", raw, re.MULTILINE)
    author = re.search(r"^Author:\s*(.+)$", raw, re.MULTILINE)
    start = re.search(r"^\*\*\* ?START OF.*$", raw, re.MULTILINE)
    end = re.search(r"^\*\*\* ?END OF.*$", raw, re.MULTILINE)
    body = raw[start.end() if start else 0 : end.start() if end else len(raw)]
    return (body.strip(),
            title.group(1).strip() if title else "Untitled",
            author.group(1).strip() if author else "")


def from_gutenberg(book_id: str) -> Text:
    book_id = book_id.strip().lstrip("#")
    if not book_id.isdigit():
        raise SourceError("Enter the book's number, e.g. 7256 for The Gift of the Magi.")
    url = GUTENBERG_URL.format(id=book_id)
    try:
        with urllib.request.urlopen(url, timeout=20) as response:
            raw = response.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        raise SourceError(f"Gutenberg has no plain-text book #{book_id}.") from e
    except urllib.error.URLError as e:
        raise SourceError("Couldn't reach Project Gutenberg.") from e
    body, title, author = strip_gutenberg(raw)
    return from_raw(_check(body), title=title, author=author)
