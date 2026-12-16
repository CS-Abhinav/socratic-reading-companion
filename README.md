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

> Status: Phase 1 built; scripted citation check done on a local model; user study not run yet.
> Reader features below are live in the public view; the study view is frozen (see "Two views").

The same question in both modes, answered by Qwen 2.5 7B running locally (real replies, not edited):

| Companion mode | Baseline mode (study view) |
|---|---|
| ![Companion mode: a "text says" segment with a verified quote from P23, and an "interpretation" segment whose quote is flagged as found in P21, not the cited P20; ends with a question back to the reader](docs/screenshots/companion-mode-qwen-local.png) | ![Baseline mode: a plain answer with no labels, citations or question](docs/screenshots/baseline-mode-qwen-local.png) |

In the companion reply, 1 of 2 citations verified: the second quote is real but sits in P21, not
the P20 it names, and the app says so instead of hiding it.

## What a reader can do

- **Read** a built-in story, paste your own, upload a `.txt` or Word file, or open any Project Gutenberg
  book by number (up to 30,000 words; for a novel, one chapter at a time).
- **Talk with Marginalia.** It asks rather than tells, quotes the page for every claim, and labels each
  statement *Text says*, *Interpretation*, *Context* (an outside fact) or *Speculation*.
- **Follow a citation.** Click a passage number in a reply to jump to that passage. If a quote sits in a
  different passage than the one cited, "found in P21" links to where it really is.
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
reader message ──► prompts.py (system prompt per mode + all passages) ──► llm.py ──► Claude or a local model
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
| `reader/llm.py` | One function, `respond()`, with two backends: the Claude API or a local model via Ollama. Companion mode constrains replies to a JSON schema so citations arrive as data, not text to scrape. |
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

For each citation `(passage_id, quote)` the quote is normalised (quotation marks and apostrophes
ignored, dashes, whitespace, case, Gutenberg `_italics_` markers, punctuation at the edges) and must
appear as an exact substring of the cited passage. Outcomes: `verified`, `wrong_passage` (real quote, wrong
passage), `not_found` (paraphrase or invention), `unknown_passage`. Ellipses that splice two
fragments fail on purpose: the prompt asks for contiguous quotes. Each reply shows "n of m citations
verified", and failures are shown to the reader in red rather than hidden.

The rule changed once. Originally curly and straight quotation marks were treated as equal but still
had to be present. After the first citation check (below), 4 quotes matched the story word for word
but used ‘…’ where the text has “…”, or left out a closing mark mid-quote, so quotation marks are now
ignored. Because this change was made after seeing results, both rates are reported, and
`check_citation(..., strict=True)` still applies the original rule.

## Run it

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
export ANTHROPIC_API_KEY=...        # never committed
streamlit run app.py
```

**No API credit? Run a free local model** with [Ollama](https://ollama.com). The prompts and JSON
schema are the same; only the model changes, so results must name the model that produced them.

```bash
brew install ollama && ollama serve        # in its own terminal
ollama pull qwen2.5:7b                     # ~4.7 GB, runs on a 16 GB Mac
READER_BACKEND=ollama streamlit run app.py
```

No model at all? `READER_FAKE_LLM=1 streamlit run app.py` runs with canned replies (one verified
citation, one deliberate failure) so you can try the interface. Those replies are fixed, not answers.

| Variable | Default | |
|---|---|---|
| `READER_BACKEND` | `claude` | `claude` or `ollama` |
| `READER_MODEL` | `claude-opus-5-5` (`qwen2.5:7b` with Ollama) | Model ID |
| `READER_EFFORT` | `low` | Claude thinking effort; chat turns don't need more |
| `OLLAMA_URL` | `http://localhost:11434` | Where Ollama listens |
| `READER_LOG_DIR` | `logs/` | Where session JSON goes |

**Study view:** `http://localhost:8501/?study=1&pid=R03&mode=baseline&text=the_bet` adds a sidebar
(participant, mode, story, live verification rate), a consent notice and an End session button.
See [study/PROTOCOL.md](study/PROTOCOL.md).

```bash
pytest -q                                  # splitting, verification, logging, app smoke tests
python scripts/eval_citations.py           # scripted citation check: 40 questions, real API calls
READER_BACKEND=ollama python scripts/eval_citations.py   # same check on the local model
python scripts/analyze.py --survey study/survey.csv
```

**Public demo limits** (reader view only): 20 messages per visit and 300 per day across all visitors
(`READER_TURNS_PER_VISIT`, `READER_TURNS_PER_DAY`). Public conversations are not stored; only study
sessions are logged.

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

Study materials: [run sheet with consent script and links](study/RUN_SHEET.md),
quizzes for [The Bet](study/quiz_the_bet.md) and [The Gift of the Magi](study/quiz_gift_of_the_magi.md),
[answer key](study/answer_key.md).

### Results so far

**Citation check (scripted, not a user study).** 40 reader-style questions I wrote (20 per story:
factual, "why", right and wrong claims, open starts), each in a fresh companion-mode conversation
with the frozen study prompt. Run on 16 Dec 2026 with **Qwen 2.5 7B, running locally through Ollama**,
not Claude: the Claude API needs paid credit. Raw replies:
[evals/citation_check_2026-12-16_qwen2.5-7b.json](evals/citation_check_2026-12-16_qwen2.5-7b.json).

| | Verified | Rate |
|---|---|---|
| Original rule (quotation marks must match) | 32 / 45 | 71.1% |
| Current rule (quotation marks ignored) | 36 / 45 | 80.0% |

The 9 failures under the current rule:

- **8 wrong passage.** The words are real but the passage number is wrong, usually the passage
  just before the right one (P19 for P20). This is the model's main weakness.
- **1 misquote.** "In the *fifth* year the piano was silent": the story says *second*. A changed
  fact inside quotation marks, which is exactly what verification is for.

No quote was invented outright. 2 of 40 replies cited nothing, and 36 of 49 segments were labelled
*text says*. Median time per question was about 7 seconds on a 16 GB Apple Silicon Mac.
The same check on Claude has not been run.

**User study:** not run yet.

## Limitations

- A small, self-selected sample from one club; results are indicative, not conclusive.
- "Refers to the text" is a crude proxy for close reading.
- Verification checks that a quote exists where cited, not that it supports the claim.
- The citation check uses 40 questions I wrote, one model (Qwen 2.5 7B) and one run; it shows how
  that model cites, not how readers use the tool.
- The quotation-mark rule was relaxed after seeing the first results; both rates are reported.
- Each participant reads each story once, so story difficulty and mode are only separated by
  counterbalancing.

## Roadmap

Public deploy (rate limits are built; it needs an API key with credit, since a local model can't
run on Streamlit Community Cloud); the same citation check on Claude; the user study; PDF upload.
