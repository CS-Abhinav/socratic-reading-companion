import json

from reader import llm
from reader.prompts import BASELINE, COMPANION, STUDY, system_prompt
from reader.texts import load_builtin
from reader.verify import check_citation


def test_parse_companion():
    raw = json.dumps({"segments": [{"label": "text_says", "content": "c",
                                    "citations": [{"passage_id": "P1", "quote": "q"}]}],
                      "question": "Why?"})
    reply = llm.parse_companion(raw)
    assert reply.segments[0].label == "text_says"
    assert reply.citations[0].passage_id == "P1"
    assert reply.question == "Why?"


def test_fake_reply_has_one_good_and_one_bad_citation(monkeypatch):
    monkeypatch.setenv("READER_FAKE_LLM", "1")
    text = load_builtin("gift_of_the_magi")
    reply = llm.respond(COMPANION, text, [{"role": "user", "content": "hi"}])
    statuses = [check_citation(text, c.passage_id, c.quote).ok for c in reply.citations]
    assert statuses == [True, False]
    assert llm.respond(BASELINE, text, []).segments is None


def test_prompts_include_every_passage_and_differ_by_mode():
    text = load_builtin("the_bet")
    comp, base = system_prompt(COMPANION, text, STUDY), system_prompt(BASELINE, text)
    assert all(f"[{p.id}]" in comp and f"[{p.id}]" in base for p in text.passages)
    assert "text_says" in comp and "text_says" not in base


def test_session_log_round_trip(tmp_path, monkeypatch):
    from reader import session_log
    monkeypatch.setattr(session_log, "LOG_DIR", tmp_path)
    log = session_log.SessionLog(participant_id="R01", mode=COMPANION, text_id="the_bet", model="m")
    log.add_user("hello")
    log.add_assistant("{}", citations=[{"passage_id": "P1", "quote": "q", "status": "verified"}])
    log.end()
    data = session_log.load(log.path)
    assert data["participant_id"] == "R01"
    assert [m["role"] for m in data["messages"]] == ["user", "assistant"]
    assert data["ended_at"] is not None
    assert list(tmp_path.glob("*.tmp")) == []
