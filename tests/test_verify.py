import pytest

from reader.texts import Text, split_into_passages
from reader.verify import (NOT_FOUND, UNKNOWN_PASSAGE, VERIFIED, WRONG_PASSAGE,
                           check_citation, normalise, verification_rate)

RAW = (
    "One dollar and eighty-seven cents. That was all. And sixty cents of it\n"
    "was in pennies.\n\n"
    "“I don’t agree with you,” said their host the banker. If one may judge _a priori_, "
    "the death penalty is more moral—so he said."
)
TEXT = Text(id="t", title="T", author="A", year=0, source="test",
            passages=split_into_passages(RAW, min_chars=10))


def test_fixture_has_two_passages():
    assert [p.id for p in TEXT.passages] == ["P1", "P2"]


@pytest.mark.parametrize("quote", [
    "One dollar and eighty-seven cents.",
    "one dollar and eighty-seven cents",          # case and trailing full stop
    "sixty cents of it was in pennies",           # spans a wrapped line
    "“One dollar and eighty-seven cents”",  # wrapped in curly quotes
])
def test_verified(quote):
    assert check_citation(TEXT, "P1", quote).status == VERIFIED


def test_straight_vs_curly_apostrophes_and_dashes():
    assert check_citation(TEXT, "P2", "I don't agree with you").ok
    assert check_citation(TEXT, "P2", "more moral--so he said").status == NOT_FOUND  # double hyphen is not a dash
    assert check_citation(TEXT, "P2", "more moral-so he said").ok


def test_gutenberg_italics_underscores_ignored():
    assert check_citation(TEXT, "P2", "if one may judge a priori").ok


def test_passage_id_forms():
    assert check_citation(TEXT, "p1", "That was all").ok
    assert check_citation(TEXT, "1", "That was all").ok


def test_wrong_passage():
    r = check_citation(TEXT, "P2", "That was all")
    assert r.status == WRONG_PASSAGE and r.found_in == "P1"


def test_paraphrase_fails():
    assert check_citation(TEXT, "P1", "Only one dollar and eighty-seven cents").status == NOT_FOUND


def test_ellipsis_join_fails():
    assert check_citation(TEXT, "P1", "One dollar ... pennies").status == NOT_FOUND


def test_empty_quote_fails():
    assert check_citation(TEXT, "P1", "  \"\" ").status == NOT_FOUND


def test_unknown_passage():
    assert check_citation(TEXT, "P99", "That was all").status == UNKNOWN_PASSAGE


def test_normalise():
    assert normalise("  “Hello—World.” ") == "hello-world"


def test_verification_rate():
    ok = check_citation(TEXT, "P1", "That was all")
    bad = check_citation(TEXT, "P1", "nope")
    assert verification_rate([ok, ok, bad]) == pytest.approx(2 / 3)
    assert verification_rate([]) is None


def test_quotation_mark_style_is_ignored_but_strict_rule_still_counts_it():
    # The text has “I don’t agree with you,” said ... ; the model wrote single quotes
    # and dropped the closing mark in the middle.
    quote = "'I don't agree with you, said their host"
    assert check_citation(TEXT, "P2", quote).status == VERIFIED
    assert check_citation(TEXT, "P2", quote, strict=True).status == NOT_FOUND


def test_changed_word_still_fails_without_quote_marks():
    assert check_citation(TEXT, "P2", "I do agree with you").status == NOT_FOUND
