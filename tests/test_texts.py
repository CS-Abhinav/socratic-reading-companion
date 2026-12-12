from reader.texts import BUILTIN, load_builtin, paragraphs, split_into_passages


def test_paragraphs_unwrap_hard_line_breaks():
    raw = "One line\nwrapped here.\n\nSecond   paragraph.\n"
    assert paragraphs(raw) == ["One line wrapped here.", "Second paragraph."]


def test_short_paragraphs_merge_until_min_chars():
    raw = "\n\n".join(["Hi."] * 7 + ["x" * 50])
    passages = split_into_passages(raw, min_chars=20)
    assert [p.id for p in passages] == ["P1", "P2"]
    # Short paragraphs merged; no paragraph is ever split.
    assert all(len(p.text) >= 20 for p in passages)
    assert sum(p.text.count("Hi.") for p in passages) == 7


def test_trailing_remainder_joins_previous_passage():
    raw = "a" * 30 + "\n\n" + "tail"
    passages = split_into_passages(raw, min_chars=20)
    assert len(passages) == 1
    assert passages[0].text.endswith("tail")


def test_no_text_is_lost():
    raw = "\n\n".join(f"Paragraph {i} " + "word " * i for i in range(40))
    joined = " ".join(p.text.replace("\n\n", " ") for p in split_into_passages(raw))
    assert joined.split() == " ".join(paragraphs(raw)).split()


def test_builtin_texts_load():
    for text_id in BUILTIN:
        text = load_builtin(text_id)
        assert 10 < len(text.passages) < 80
        assert text.passages[0].id == "P1"
        assert "Gutenberg" not in " ".join(p.text for p in text.passages)


def test_builtin_openings_and_endings():
    magi = load_builtin("gift_of_the_magi")
    assert magi.passages[0].text.startswith("One dollar and eighty-seven cents.")
    assert magi.passages[-1].text.endswith("They are the magi.")
    bet = load_builtin("the_bet")
    assert bet.passages[0].text.startswith("IT WAS a dark autumn night.")
    assert bet.passages[-1].text.endswith("fireproof safe.")
