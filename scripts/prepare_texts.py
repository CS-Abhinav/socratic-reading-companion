"""Extract the two built-in stories from the raw Project Gutenberg files.

Run once:  python scripts/prepare_texts.py

Sources (public domain):
  data/raw/pg7256.txt  O. Henry, "The Gift of the Magi" (Gutenberg #7256)
  data/raw/pg1732.txt  Anton Chekhov, "The Schoolmistress and Other Stories",
                       tr. Constance Garnett (Gutenberg #1732); we cut out "The Bet".

Output: data/texts/<id>.txt, plain story text with paragraphs separated by
blank lines and no Gutenberg header or licence.
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "texts"


def read_raw(name: str) -> list[str]:
    text = (RAW / name).read_text(encoding="utf-8").replace("\r\n", "\n")
    return text.split("\n")


def between(lines: list[str], start: str, end: str) -> str:
    """Lines after the first line equal to `start` (stripped) and before the
    first later line equal to `end`."""
    stripped = [line.strip() for line in lines]
    i = stripped.index(start)
    j = stripped.index(end, i + 1)
    return "\n".join(lines[i + 1 : j]).strip() + "\n"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)

    magi = read_raw("pg7256.txt")
    # The story body starts after the "by O. Henry" byline.
    body = between(magi, "by O. Henry", "*** END OF THE PROJECT GUTENBERG EBOOK THE GIFT OF THE MAGI ***")
    (OUT / "gift_of_the_magi.txt").write_text(body, encoding="utf-8")

    chekhov = read_raw("pg1732.txt")
    # "THE BET" appears twice: once in the contents (indented), once as the
    # heading. Skip past the contents by searching after its last entry.
    stripped = [line.strip() for line in chekhov]
    heading = [i for i, s in enumerate(stripped) if s == "THE BET" and not chekhov[i].startswith(" ")][0]
    end = stripped.index("THE HEAD-GARDENER’S STORY", heading)
    body = "\n".join(chekhov[heading + 1 : end]).strip() + "\n"
    (OUT / "the_bet.txt").write_text(body, encoding="utf-8")

    for path in sorted(OUT.glob("*.txt")):
        print(f"{path.name}: {len(path.read_text(encoding='utf-8').split())} words")


if __name__ == "__main__":
    main()
