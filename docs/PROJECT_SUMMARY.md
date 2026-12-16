# Project summary for CV and motivation letter

Written 16 Dec 2026 from the repo, the logs and `evals/`. Only real data is used: anything not built
or not measured says **Not done**. No participant study has run yet, so every user-study number is
Not done. The only measured numbers come from a scripted citation check on a local model
(Qwen 2.5 7B), not Claude.

## 1. STATUS

**What works end to end right now** (run locally, on Qwen 2.5 7B through Ollama):

- **Reader view:** pick a story, ask a question, and get a labelled reply. Every quote in the reply is
  checked against the text and marked verified or failed.
- **Clickable citations:** a passage number in a reply jumps to that passage. A misattributed quote
  links to the passage it really comes from.
- **Study view:** consent notice, participant ID, mode and story chosen through a hidden URL setting,
  a JSON log written after every turn, and an End session button.
- **Bring your own text:** paste text, upload a `.txt` or `.docx` file, or load a Project Gutenberg book.
- **Reader tools:** highlight or underline a passage, ask about a selected passage, export notes as
  Markdown, focus mode and text size.
- **Public demo limits:** 20 messages per visit and 300 per day; public conversations are not stored.
- **Citation check script:** 40 scripted questions, with both verification rules reported.
- **Tests:** 47 automated tests, all passing. The GitHub Actions run passes on every push.

**Planned in PROJECT_BRIEF.md but not built yet:**

- **Live public demo:** Not done. The demo limits and the server-side key handling are built, but
  deploying needs a Claude API key with credit. A local model can't run on Streamlit Community Cloud.
- **User study** (6–10 Literary Club members): Not done. Run sheet, quizzes, answer key and survey
  template are ready; no sessions have run.
- **Results from Claude:** Not done. The Claude backend is built but has never answered a request,
  because the API account has no credit.
- **Phase 3** (20+ readers, history texts, write-up): Not done.

## 2. WHAT WAS BUILT

- **Tech stack:**
  - Python and Streamlit, with no custom JavaScript.
  - Two model backends: the Claude API through the Anthropic SDK (structured JSON output, prompt
    caching; built but never run), and Qwen 2.5 7B run locally through Ollama, which produced every
    real result.
  - pandas for analysis and pytest for tests; GitHub Actions runs the tests. `.docx` reading and
    Gutenberg download use only the standard library.
- **Companion mode:**
  - Every reply is split into labelled parts: *Text says*, *Interpretation*, *Speculation*.
  - Each claim cites a passage number and an exact quote, enforced by a JSON schema.
  - Each citation is marked verified or failed in the reply; cited passages are highlighted and
    clickable.
  - Every reply ends with a guiding question.
- **Baseline mode:** a plain, direct answer with no labels, no citations and no question back. It uses
  the same text pane and the same model, and is reachable only through the study view.
- **How citation verification works:** each quote is compared with the passage it names after
  removing differences that don't change wording: case, spacing, dash style and quotation marks. It
  must then appear word for word. A failed quote is marked either as found in a different passage or
  as not in the text at all, and failures are shown to the reader, not hidden.
- **Repo:** https://github.com/CS-Abhinav/socratic-reading-companion
- **Live demo:** Not done.

## 3. RESULTS

- **Participants:** Not done.
- **Texts and session setup:** Not done. Planned: within-subjects design, Chekhov's *The Bet* and
  O. Henry's *The Gift of the Magi*, mode and story order counterbalanced, about 15 minutes per session.
- **Per mode (companion vs baseline):**
  - Average quiz score (out of 5): Not done.
  - Score on the 2 fact-vs-interpretation questions: Not done.
  - Average engagement rating (1–5): Not done.
  - Average reader turns and message length: Not done.
  - How often readers quoted or referred to the text: Not done.
- **Citation verification rate in companion mode** (scripted check, not participants):
  - 40 scripted questions (20 per story), one per fresh conversation, using the frozen study prompt
    on Qwen 2.5 7B, run on 16 Dec 2026.
  - Current rule: **36/45 citations verified (80.0%)**.
  - Original rule: **32/45 (71.1%)**. Quotation marks had to match under that rule; it was relaxed
    after seeing these results, so both numbers are reported.
  - By story, current rule (original rule in brackets): *The Bet* 19/24 (18/24), *The Gift of the
    Magi* 17/21 (14/21).
  - Raw data: `evals/citation_check_2026-12-16_qwen2.5-7b.json`.
- **Participant quotes:** Not done.

## 4. FINDINGS & LIMITATIONS

**Findings** (from the scripted citation check only):

1. **The local 7B model almost never invented text.** Of 45 quotes, 1 changed a fact ("fifth year"
   where the story says "second"). 8 were real quotes attributed to the wrong passage, usually the
   neighbouring one.
2. **How strict the matching is changes the headline number.** 4 quotes were word for word correct
   but used different quotation marks, which moves the rate from 71.1% to 80.0%.
3. **Whether companion mode makes people read more closely:** Not done, since no participants have
   taken part.

**Limitations:**

- No user study yet. The planned 10–11 Dec sessions did not happen.
- The 40 questions were written for the project, not by readers.
- One model (a local 7B, not Claude), one run, one prompt.
- The verification rule was changed after seeing results.
- Verification checks that a quote exists where it's cited, not that it supports the claim.
- No public deployment.

## 5. CV LINE

- Built *Marginalia*, a Socratic reading companion (Python, Streamlit, LLM with structured outputs).
  It labels text vs. interpretation and checks every quote against the text automatically; on 40 test
  questions, 36/45 of a local 7B model's citations were verified (80%).

## Screenshots

Both screenshots show real Qwen 2.5 7B replies to the same question in *The Bet*.

- `docs/screenshots/companion-mode-qwen-local.png`: companion mode, with one verified citation and one
  flagged "found in P21, not here".
- `docs/screenshots/baseline-mode-qwen-local.png`: the same question in baseline mode.
