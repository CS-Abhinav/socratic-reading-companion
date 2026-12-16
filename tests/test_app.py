"""Smoke tests: the app starts in both views and a message gets a reply (offline)."""
from streamlit.testing.v1 import AppTest


def run(monkeypatch, tmp_path, url_params=None, message=None):
    monkeypatch.setenv("READER_FAKE_LLM", "1")
    from reader import session_log
    monkeypatch.setattr(session_log, "LOG_DIR", tmp_path)  # read at import, so patch the module
    at = AppTest.from_file("../app.py", default_timeout=30)
    for k, v in (url_params or {}).items():
        at.query_params[k] = v
    at.run()
    if message:
        at.chat_input[0].set_value(message).run()
    assert not at.exception
    return at


def test_public_view_replies_and_stores_nothing(monkeypatch, tmp_path):
    at = run(monkeypatch, tmp_path, message="Where should I start?")
    assert len(at.chat_message) == 2
    assert list(tmp_path.glob("*.json")) == []


def test_public_turn_limit(monkeypatch, tmp_path):
    monkeypatch.setenv("READER_TURNS_PER_VISIT", "1")
    at = run(monkeypatch, tmp_path, message="Hi")
    assert at.chat_input[0].disabled
    assert "limit" in at.info[0].value


def test_study_view_logs(monkeypatch, tmp_path):
    at = run(monkeypatch, tmp_path, {"study": "1", "pid": "T9", "mode": "baseline", "text": "the_bet"})
    at.button[0].click().run()  # consent
    at.chat_input[0].set_value("What was the bet?").run()
    assert not at.exception
    assert len(list(tmp_path.glob("T9_baseline_the_bet_*.json"))) == 1
