# Marginalia

*A Socratic reading companion.*

A reading tool that helps people read literature closely. Instead of summarising a story, it asks
guiding questions, ties every claim to the exact passage it comes from, and keeps three things apart
that readers (and language models) often blur:

- what the text **says**
- how it can be **interpreted**
- **speculation** beyond it

**Research question:** does a companion that asks guiding questions and grounds every claim in the
text make people read more closely than a plain question-answering chatbot?

> Status: Phase 1 built; study sessions 10–11 Dec. Reader features below are live in the public view;
> the study view is frozen (see "Two views").

## What a reader can do

- **Read** a built-in story, paste your own, upload a `.txt` or Word file, or open any Project Gutenberg
  book by number (up to 30,000 words; for a novel, one chapter at a time).
- **Talk with Marginalia.** It asks rather than tells, quotes the page for every claim, and labels each
  statement *Text says*, *Interpretation*, *Context* (an outside fact) or *Speculation*.
- **Mark the text.** Each passage has a quiet ⋯ menu: paste words from it to **highlight**, **underline**,
  or **ask** about them. Asking attaches the quote and passage number to your next message.
- **Check my reading.** Write a claim ("Jim is the more selfless of the two"). Marginalia says what kind of
  claim it is and shows the strongest passage for it and against it.
- **Focus mode** hides the conversation; **S / M / L** sets the text size.
- **Notes** downloads your marks and the conversation as Markdown.

## How it works

```
data/texts/*.txt ──► texts.py ──► numbered passages (P1…Pn) ──► shown beside the chat
                                         │
                                         ▼
reader message ──► prompts.py (system prompt per mode + all passages) ──► llm.py ──► Claude
                                                                              │
              companion: JSON {segments[label, content, citations[passage_id, quote]], question}
              baseline:  plain text
                                                                              │
                                         verify.py ◄── every cited quote ─────┘
                                         │  string-match against the cited passage
                                         ▼
                           app.py renders ✓/✗ per citation · session_log.py writes JSON
```

| Module | Job |
|---|---|
| `reader/texts.py` | Load a story, split it into passages. Paragraphs are never cut; short ones merge until a passage has ≥350 characters. |
| `reader/prompts.py` | The two system prompts and the JSON schema for companion replies. |
| `reader/llm.py` | One function, `respond()`. Companion mode uses structured outputs so citations arrive as data, not text to scrape. |
| `reader/verify.py` | Citation verification (below), and `locate()` to find a reader's quote for highlighting. |
| `reader/sources.py` | Pasted text, `.txt`, `.docx` (standard library only) and Project Gutenberg. |
| `reader/notebook.py` | Reader marks and the Markdown notes export. |
| `reader/ui.py` | The small bits of HTML/CSS that make the text look like a page. |
| `reader/session_log.py` | One JSON file per session, rewritten after every turn. |
| `app.py` | Streamlit UI. |
| `scripts/analyze.py` | Per-mode metrics from logs (+ survey CSV). |

### The two modes

| | Companion (the product) | Baseline (for the study) |
|---|---|---|
| Behaviour | Asks guiding questions, nudges the reader back to the text | Answers directly |
| Grounding | Every claim cites a passage ID and quotes it | No citation requirement |
| Labels | Text says / Interpretation / Speculation | None |

Both modes see the same numbered story, so the study compares behaviour and grounding, not access
to the text. Baseline is only reachable through the study view.

### Two views

| | Reader view (default) | Study view (`?study=1`) |
|---|---|---|
| Prompt | Marginalia: personality, *Context* label, Check my reading | The Phase 1 prompt, frozen |
| Tools | Marks, ask-about, uploads, focus, notes | Text and chat only |
| Header | Marginalia | Neutral "Reading companion" in both modes |

The study prompt is frozen so the results describe the tool participants actually used;
`tests/test_prompts.py` fails if its text changes. Reader features were added without JavaScript:
the passage menus are Streamlit popovers, and a reader's quote is found with the same matching
used to verify the model's citations.

### Citation verification

For each citation `(passage_id, quote)` the quote is normalised (curly/straight quotes, dashes,
whitespace, case, Gutenberg `_italics_` markers, punctuation at the edges) and must appear as an
exact substring of the cited passage. Outcomes: `verified`, `wrong_passage` (real quote, wrong
passage), `not_found` (paraphrase or invention), `unknown_passage`. Ellipses that splice two
fragments fail on purpose: the prompt asks for contiguous quotes. Each reply shows "n of m citations
verified", and failures are shown to the reader in red rather than hidden.

## Run it

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
export ANTHROPIC_API_KEY=...        # never committed
streamlit run app.py
```

No key? `READER_FAKE_LLM=1 streamlit run app.py` runs with canned replies (one verified citation,
one deliberate failure) so you can try the interface.

| Variable | Default | |
|---|---|---|
| `READER_MODEL` | `claude-opus-5-5` | Model ID |
| `READER_EFFORT` | `low` | Thinking effort; chat turns don't need more |
| `READER_LOG_DIR` | `logs/` | Where session JSON goes |

**Study view:** `http://localhost:8501/?study=1&pid=R03&mode=baseline&text=the_bet` adds a sidebar
(participant, mode, story, live verification rate), a consent notice and an End session button.
See [study/PROTOCOL.md](study/PROTOCOL.md).

```bash
pytest -q                                          # passage splitting, verification, logging
python scripts/analyze.py --survey study/survey.csv
```

## Texts

Both public domain, from Project Gutenberg. `scripts/prepare_texts.py` cuts them out of the raw files
in `data/raw/`.

- Anton Chekhov, *The Bet* (1889), tr. Constance Garnett — 24 passages
- O. Henry, *The Gift of the Magi* (1905) — 20 passages

## Evaluation

Planned: 6–10 Literary Club members, within-subjects, counterbalanced mode × story order, ~15 min per
session. After each: 5-question quiz (3 factual, 2 says-vs-interpretation), engagement 1–5, and
"What did the tool help you notice?". From logs: reader turns, words per message, share of reader
messages that refer to the text (a passage ID or 5+ consecutive words from the story), and the
citation verification rate.

_Results: to come._

## Limitations

- A small, self-selected sample from one club; results are indicative, not conclusive.
- "Refers to the text" is a crude proxy for close reading.
- Verification checks that a quote exists where cited, not that it supports the claim.
- Each participant reads each story once, so story difficulty and mode are only separated by
  counterbalancing.

## Roadmap

Public deploy with rate limits; PDF upload; click a citation to jump to its passage.
