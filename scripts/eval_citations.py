"""Scripted citation check: how often do the model's citations match the text?

Sends a fixed set of reader questions (20 per story) to companion mode, one
question per fresh conversation, using the frozen study prompt, and checks
every citation with reader.verify. No participants involved, so report it as
"on N scripted questions", not as a user-study result.

    python scripts/eval_citations.py           # Claude API (~40 requests)
    READER_BACKEND=ollama python scripts/eval_citations.py   # local model, free
    python scripts/eval_citations.py --fake    # offline, to test the script
    python scripts/eval_citations.py --rescore evals/<file>.json   # re-check saved replies

Writes evals/citation_check_<date>_<model>.json (every reply and citation) and
prints a summary. Every citation is checked under the current verification
rule and the original strict one (see reader/verify.py), and both rates are
reported. The Claude backend needs ANTHROPIC_API_KEY in the environment
or .streamlit/secrets.toml; the Ollama backend needs `ollama serve` running.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import re
import time
from collections import Counter
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from reader import llm  # noqa: E402
from reader.prompts import COMPANION, STUDY  # noqa: E402
from reader.texts import load_builtin  # noqa: E402
from reader.verify import check_citation  # noqa: E402

# A mix of what readers actually do: factual questions, "why" questions,
# claims (right and wrong), and open starts.
QUESTIONS = {
    "the_bet": [
        "Where should I start?",
        "What was the bet about?",
        "Why did the banker make the bet?",
        "How long did the lawyer agree to stay locked up?",
        "What was the lawyer allowed to have in the lodge?",
        "What did the prisoner read in his first year?",
        "Why did he stop drinking wine?",
        "What happened in the fifth year?",
        "Why did the banker fire two shots in the garden?",
        "Why did the prisoner read the Gospel for so long?",
        "What does the image of a man swimming among the wreckage of his ship mean?",
        "Why does the banker want to kill the prisoner?",
        "The banker is just greedy.",
        "Is the prisoner wiser than everyone else at the end?",
        "What does the prisoner's letter say about books?",
        "Why does the prisoner give up the money?",
        "Why does the banker cry after reading the letter?",
        "Why does the banker lock the letter in the safe?",
        "I think the lawyer won the bet.",
        "What is Chekhov saying about the death penalty?",
    ],
    "gift_of_the_magi": [
        "Where should I start?",
        "How much money does Della have?",
        "Why does Della cry at the start?",
        "What does the description of the flat tell us?",
        "What are the two things the couple are proud of?",
        "Why does the narrator mention the Queen of Sheba and King Solomon?",
        "How much did Della get for her hair?",
        "What does Della buy for Jim?",
        "Why does Della pray before Jim comes in?",
        "How does Jim react when he sees her hair?",
        "Della is vain.",
        "What did Jim buy for Della?",
        "Why does Jim smile at the end instead of being upset?",
        "Why does the narrator call them foolish children?",
        "Are they really the wisest, or is the narrator joking?",
        "What does the narrator mean by sobs, sniffles and smiles?",
        "Jim is angry with Della.",
        "What is the 'dark assertion' the narrator says will be illuminated later?",
        "Who were the magi?",
        "Is this a happy or a sad ending?",
    ],
}


def load_key() -> None:
    if os.environ.get("ANTHROPIC_API_KEY"):
        return
    secrets = ROOT / ".streamlit" / "secrets.toml"
    if secrets.exists():
        m = re.search(r'^ANTHROPIC_API_KEY\s*=\s*"([^"]*)"', secrets.read_text(), re.MULTILINE)
        key = m.group(1) if m else ""
        if key.startswith("sk-ant-"):
            os.environ["ANTHROPIC_API_KEY"] = key
            return
    sys.exit("No API key: set ANTHROPIC_API_KEY or put it in .streamlit/secrets.toml.")


def ask_model(fake: bool) -> tuple[list[dict], dict]:
    """Send every question to the model; return the raw records and run info."""
    if fake:
        os.environ["READER_FAKE_LLM"] = "1"
    elif llm.BACKEND == "claude":
        load_key()
    records, in_tokens, out_tokens = [], 0, 0
    for text_id, questions in QUESTIONS.items():
        text = load_builtin(text_id)
        for q in questions:
            t0 = time.time()
            try:
                reply = llm.respond(COMPANION, text, [{"role": "user", "content": q}], STUDY)
            except (llm.LLMError, ValueError) as e:
                records.append({"text_id": text_id, "question": q, "error": str(e)})
                print(f"  ERROR {text_id}: {q} -> {e}")
                continue
            in_tokens += reply.input_tokens
            out_tokens += reply.output_tokens
            records.append({
                "text_id": text_id, "question": q, "seconds": round(time.time() - t0, 1),
                "segments": [{"label": s.label, "content": s.content} for s in reply.segments or []],
                "question_back": reply.question,
                "citations": [{"passage_id": c.passage_id, "quote": c.quote} for c in reply.citations],
            })
            print(f"  {len(reply.citations)} citations  {text_id}: {q}")
    run = {
        "date": date.today().isoformat(),
        "backend": "fake" if fake else llm.BACKEND,
        "model": "fake" if fake else llm.MODEL,
        "prompt": "study (frozen)",
        "questions": sum(len(v) for v in QUESTIONS.values()),
        "input_tokens": in_tokens,
        "output_tokens": out_tokens,
    }
    return records, run


def score(records: list[dict]) -> dict:
    """Check every citation under the current rule and the original strict rule
    (quotation marks must match), storing both statuses on each citation."""
    statuses, strict_statuses, labels = Counter(), Counter(), Counter()
    for r in records:
        if "error" in r:
            continue
        text = load_builtin(r["text_id"])
        labels.update(s["label"] for s in r["segments"])
        for c in r["citations"]:
            now = check_citation(text, c["passage_id"], c["quote"])
            old = check_citation(text, c["passage_id"], c["quote"], strict=True)
            c.update(status=now.status, found_in=now.found_in, status_strict=old.status)
            statuses[now.status] += 1
            strict_statuses[old.status] += 1
    total = sum(statuses.values())
    rate = lambda n: round(n / total, 4) if total else None  # noqa: E731
    return {
        "errors": sum("error" in r for r in records),
        "citations": total,
        "verified": statuses["verified"],
        "verification_rate": rate(statuses["verified"]),
        "verified_strict": strict_statuses["verified"],
        "verification_rate_strict": rate(strict_statuses["verified"]),
        "by_status": dict(statuses),
        "by_status_strict": dict(strict_statuses),
        "labels": dict(labels),
        "replies_without_citations": sum(1 for r in records if "citations" in r and not r["citations"]),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fake", action="store_true", help="use canned replies, no model calls")
    ap.add_argument("--rescore", type=Path, help="re-check the citations in a saved results file "
                                                  "(no model calls) and rewrite it")
    ap.add_argument("--out", type=Path, default=ROOT / "evals")
    args = ap.parse_args()

    if args.rescore:
        path = args.rescore
        saved = json.loads(path.read_text())
        records = saved["records"]
        run = {k: v for k, v in saved["summary"].items()
               if k in ("date", "backend", "model", "prompt", "questions", "input_tokens", "output_tokens")}
    else:
        records, run = ask_model(args.fake)
        args.out.mkdir(exist_ok=True)
        suffix = "_fake" if args.fake else "_" + re.sub(r"[^A-Za-z0-9.-]+", "-", llm.MODEL)
        path = args.out / f"citation_check_{run['date']}{suffix}.json"

    summary = {**run, **score(records)}
    path.write_text(json.dumps({"summary": summary, "records": records}, indent=2, ensure_ascii=False))

    total = summary["citations"]
    print(f"\n{summary['questions']} questions, {summary['errors']} errors, model {summary['model']}")
    if total:
        print(f"Citations verified: {summary['verified']}/{total} = {summary['verification_rate']:.1%}"
              f"   (original strict rule: {summary['verified_strict']}/{total}"
              f" = {summary['verification_rate_strict']:.1%})")
    print(f"By status: {summary['by_status']}   strict: {summary['by_status_strict']}")
    print(f"Labels used: {summary['labels']}")
    print(f"Tokens: {summary['input_tokens']:,} in, {summary['output_tokens']:,} out")
    print(f"Wrote {path}")


if __name__ == "__main__":
    main()
