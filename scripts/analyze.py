"""Summarise study sessions by mode.

    python scripts/analyze.py                 # logs only
    python scripts/analyze.py --survey study/survey.csv

Log metrics (per session, then averaged per mode):
  reader_turns          messages the reader sent
  avg_words             mean words per reader message
  text_refs             reader messages that refer to the text: name a passage
                        ("P4"), or reuse 5+ consecutive words from the story
  text_ref_rate         text_refs / reader_turns
  citations, verified   model citations and how many matched the text
  verification_rate     verified / citations (companion mode only)

Survey CSV (one row per participant x session), columns:
  participant_id, mode, text_id, quiz_factual (0-3), quiz_says_vs_interp (0-2),
  engagement (1-5), noticed (free text)

Sessions with fewer than one reader turn (opened, never used) are dropped.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from reader.texts import load_builtin  # noqa: E402

PASSAGE_REF = re.compile(r"\bP\d{1,3}\b", re.IGNORECASE)


def words(s: str) -> list[str]:
    return re.findall(r"[a-z']+", s.lower().replace("’", "'"))


def ngrams(tokens: list[str], n: int) -> set[tuple[str, ...]]:
    return {tuple(tokens[i : i + n]) for i in range(len(tokens) - n + 1)}


_text_ngrams: dict[str, set] = {}


def refers_to_text(message: str, text_id: str, n: int = 5) -> bool:
    if PASSAGE_REF.search(message):
        return True
    if text_id not in _text_ngrams:
        text = load_builtin(text_id)
        _text_ngrams[text_id] = ngrams(words(" ".join(p.text for p in text.passages)), n)
    return bool(ngrams(words(message), n) & _text_ngrams[text_id])


def session_row(log: dict) -> dict:
    user_msgs = [m["content"] for m in log["messages"] if m["role"] == "user"]
    cites = [c for m in log["messages"] if m["role"] == "assistant" for c in m.get("citations") or []]
    verified = sum(c["status"] == "verified" for c in cites)
    refs = sum(refers_to_text(m, log["text_id"]) for m in user_msgs)
    return {
        "participant_id": log["participant_id"],
        "mode": log["mode"],
        "text_id": log["text_id"],
        "session_id": log["session_id"],
        "reader_turns": len(user_msgs),
        "avg_words": sum(len(m.split()) for m in user_msgs) / len(user_msgs) if user_msgs else 0,
        "text_refs": refs,
        "text_ref_rate": refs / len(user_msgs) if user_msgs else 0,
        "citations": len(cites),
        "verified": verified,
        "verification_rate": verified / len(cites) if cites else None,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--logs", type=Path, default=ROOT / "logs")
    ap.add_argument("--survey", type=Path)
    ap.add_argument("--out", type=Path, default=ROOT / "results")
    args = ap.parse_args()

    logs = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(args.logs.glob("*.json"))]
    logs = [log for log in logs if log["participant_id"] != "public"]
    sessions = pd.DataFrame([session_row(log) for log in logs])
    if sessions.empty:
        print(f"No study logs in {args.logs}")
        return
    sessions = sessions[sessions.reader_turns > 0]

    if args.survey:
        survey = pd.read_csv(args.survey)
        sessions = sessions.merge(survey, on=["participant_id", "mode", "text_id"], how="left")

    args.out.mkdir(exist_ok=True)
    sessions.to_csv(args.out / "sessions.csv", index=False)

    metrics = ["reader_turns", "avg_words", "text_ref_rate"]
    if args.survey:
        metrics += ["quiz_factual", "quiz_says_vs_interp", "engagement"]
    by_mode = sessions.groupby("mode")[metrics].agg(["mean", "std"]).round(2)
    by_mode.insert(0, ("n", ""), sessions.groupby("mode").size())

    print(f"{sessions.participant_id.nunique()} participants, {len(sessions)} sessions\n")
    print(by_mode.to_string(), "\n")

    comp = sessions[sessions["mode"] == "companion"]
    total, ok = comp.citations.sum(), comp.verified.sum()
    if total:
        print(f"Companion citations verified: {ok}/{total} = {ok / total:.1%}")
    by_mode.to_csv(args.out / "by_mode.csv")
    print(f"\nWrote {args.out / 'sessions.csv'} and {args.out / 'by_mode.csv'}")


if __name__ == "__main__":
    main()
