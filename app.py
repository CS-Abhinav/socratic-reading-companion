"""Marginalia, a Socratic reading companion: the Streamlit app.

Run:  streamlit run app.py

Reader view (default): choose a story or bring your own, read, mark passages,
    ask about them, check your own reading, download your notes.
Study view (?study=1): the Phase 1 study exactly as participants saw it. A
    sidebar sets participant ID, mode and story; the frozen study prompts are
    used and the reader tools are hidden, so the study stays comparable.
    Links can pre-fill it: ?study=1&pid=R03&mode=baseline&text=the_bet
"""

from __future__ import annotations

import os
from datetime import date

import streamlit as st

from reader import llm, sources, ui
from reader.notebook import Mark, build_markdown
from reader.prompts import CHECK_PREFIX, COMPANION, MODES, READER, STUDY
from reader.session_log import NullLog, SessionLog
from reader.texts import BUILTIN, Text, load_builtin
from reader.verify import check_citation, locate, verification_rate

params = st.query_params
study = params.get("study") == "1"
st.set_page_config(page_title="Reading companion" if study else ui.APP_NAME, page_icon="📖", layout="wide")

state = st.session_state

# The API key comes from the environment, or else from .streamlit/secrets.toml
# (git-ignored locally; the "Secrets" box on Streamlit Community Cloud).
if not os.environ.get("ANTHROPIC_API_KEY"):
    try:
        os.environ["ANTHROPIC_API_KEY"] = st.secrets["ANTHROPIC_API_KEY"]
    except (KeyError, FileNotFoundError, st.errors.StreamlitSecretNotFoundError):
        pass  # no key: the chat shows "No valid API key" when used
version = STUDY if study else READER
builtin_ids = list(BUILTIN)

# ------------------------------------------------------------------ settings

if study:
    with st.sidebar:
        st.markdown("### Study session")
        pid = st.text_input("Participant ID", value=params.get("pid", ""), placeholder="e.g. R03").strip()
        mode = st.radio("Mode", MODES, horizontal=True,
                        index=MODES.index(params["mode"]) if params.get("mode") in MODES else 0)
        text_id = st.selectbox("Story", builtin_ids, format_func=lambda t: BUILTIN[t]["title"],
                               index=builtin_ids.index(params["text"]) if params.get("text") in builtin_ids else 0)
else:
    pid, mode = "public", COMPANION
    text_id = state.get("text_id", builtin_ids[0])

text: Text = state.custom if text_id == "custom" else load_builtin(text_id)

# A new participant, mode or text starts a fresh session.
key = (pid, mode, text_id, state.get("custom_version", 0))
if state.get("key") != key:
    state.key = key
    state.history = []  # what the model sees: [{"role", "content"}]
    state.turns = []  # what we render: [(role, str | Reply, checks)]
    state.marks = []  # reader's highlights and underlines: [Mark]
    state.pending = None  # passage the reader is asking about: (passage_id, quote | None)
    state.log = None
    state.consented = not study
    state.ended = False


def get_log() -> SessionLog:
    """Study sessions are written to logs/. Public visitors get a NullLog:
    same interface, nothing stored."""
    if state.log is None:
        cls = SessionLog if study else NullLog
        state.log = cls(participant_id=pid, mode=mode, text_id=text.id, model=llm.MODEL)
    return state.log


# Limits for the public demo, so one visitor (or a bot) can't run up the API bill.
# The study view has no limits.
PUBLIC_TURNS_PER_VISIT = int(os.environ.get("READER_TURNS_PER_VISIT", 20))
PUBLIC_TURNS_PER_DAY = int(os.environ.get("READER_TURNS_PER_DAY", 300))


@st.cache_resource
def daily_counter() -> dict:
    """One counter shared by every visitor of this running app."""
    return {"date": None, "count": 0}


def public_limit_reached() -> str | None:
    """A message for the reader if a limit is hit, else None."""
    if study:
        return None
    counter = daily_counter()
    if counter["date"] != date.today():
        counter.update(date=date.today(), count=0)
    if sum(1 for role, *_ in state.turns if role == "user") >= PUBLIC_TURNS_PER_VISIT:
        return (f"That's the {PUBLIC_TURNS_PER_VISIT}-message limit for one visit of this demo. "
                "Download your notes, or run it yourself from the GitHub repo.")
    if counter["count"] >= PUBLIC_TURNS_PER_DAY:
        return "The demo has reached today's message limit. Please come back tomorrow."
    return None


# ------------------------------------------------------------------ callbacks
# Streamlit runs these when a button is clicked, before the page is redrawn.

def on_mark(passage, kind: str) -> None:
    """Highlight, underline or ask about the words typed into a passage's menu."""
    field = f"q_{passage.id}"
    quote = state.get(field, "").strip()
    state[f"err_{passage.id}"] = ""
    if not quote and kind != "ask":
        state[f"err_{passage.id}"] = "Paste some words from this passage first."
        return
    span = locate(passage.text, quote) if quote else None
    if quote and span is None:
        state[f"err_{passage.id}"] = f"Those words aren't in {passage.id}. Copy them exactly from the text."
        return
    if kind == "ask":
        state.pending = (passage.id, passage.text[span[0]:span[1]] if span else None)
    else:
        mark = Mark(passage.id, span[0], span[1], passage.text[span[0]:span[1]], kind)
        state.marks.append(mark)
        get_log().add_event("mark", passage_id=mark.passage_id, quote=mark.quote, kind=kind)
    state[field] = ""


def on_unmark(index: int) -> None:
    state.marks.pop(index)


def on_load(kind: str) -> None:
    """Load the reader's own text from the 'Your own text' menu."""
    state.load_error = ""
    try:
        if kind == "paste":
            new = sources.from_paste(state.get("paste_text", ""), state.get("paste_title", ""))
        elif kind == "file":
            f = state.get("upload_file")
            if f is None:
                raise sources.SourceError("Choose a file first.")
            new = sources.from_upload(f.name, f.getvalue())
        else:
            new = sources.from_gutenberg(state.get("gutenberg_id", ""))
    except sources.SourceError as e:
        state.load_error = str(e)
        return
    state.custom = new
    state.custom_version = state.get("custom_version", 0) + 1
    state.text_id = "custom"


# ------------------------------------------------------------------ header

st.markdown(ui.css(state.get("text_size", "M")), unsafe_allow_html=True)
if study:
    # Neutral header: participants see the same page in both modes.
    st.markdown('<h1 class="app-title">Reading companion</h1>', unsafe_allow_html=True)
else:
    st.markdown(f'<h1 class="app-title">{ui.APP_NAME}</h1>'
                '<p class="app-sub">A reading companion that asks rather than tells, quotes the page for '
                "every claim, and keeps what the text <b>says</b> apart from what we make of it.</p>",
                unsafe_allow_html=True)

if study and not state.consented:
    st.info(
        "**Before you start.** This session records: an anonymous participant ID, which version of the "
        "tool you used, the story, your messages and the tool's replies, with timestamps. "
        "No names, emails or other personal details. You can stop at any time."
    )
    if st.button("I understand, start the session", type="primary", disabled=not pid):
        state.consented = True
        st.rerun()
    if not pid:
        st.caption("Enter a participant ID in the sidebar first.")
    st.stop()

# ------------------------------------------------------------------ toolbar (reader view)

focus = False
if not study:
    options = builtin_ids + (["custom"] if "custom" in state else [])

    def story_label(t: str) -> str:
        if t == "custom":
            return f"Your text: {state.custom.title}"
        return f'{BUILTIN[t]["title"]}, {BUILTIN[t]["author"].split(" (")[0]}'

    c_story, c_own, c_size, c_focus, c_notes = st.columns([3, 1.3, 1.2, 0.9, 0.9], vertical_alignment="center")
    choice = c_story.selectbox("Story", options, index=options.index(text_id),
                               format_func=story_label, label_visibility="collapsed")
    if choice != text_id:
        state.text_id = choice
        st.rerun()

    with c_own.popover("Your own text", use_container_width=True):
        paste, upload, gutenberg = st.tabs(["Paste", "File", "Gutenberg"])
        with paste:
            st.text_input("Title", key="paste_title", placeholder="Title (optional)")
            st.text_area("Text", key="paste_text", height=180, label_visibility="collapsed",
                         placeholder="Paste a story, chapter or essay…")
            st.button("Read this", key="load_paste", on_click=on_load, args=("paste",))
        with upload:
            st.file_uploader("A .txt or Word (.docx) file", type=["txt", "docx"], key="upload_file")
            st.button("Read this", key="load_file", on_click=on_load, args=("file",))
        with gutenberg:
            st.text_input("Project Gutenberg book number", key="gutenberg_id", placeholder="e.g. 1952")
            st.caption("The number is in the book's address: gutenberg.org/ebooks/**1952**")
            st.button("Read this", key="load_gutenberg", on_click=on_load, args=("gutenberg",))
        if state.get("load_error"):
            st.error(state.load_error)
        st.caption(f"Up to {sources.MAX_WORDS:,} words: for a long book, use one chapter at a time.")

    c_size.segmented_control("Text size", list(ui.TEXT_SIZES), key="text_size", default="M",
                             label_visibility="collapsed")
    focus = c_focus.toggle("Focus", help="Hide the conversation and just read")
    turns_for_notes = [(role, payload) for role, payload, _ in state.turns]
    c_notes.download_button("Notes", build_markdown(text, state.marks, turns_for_notes),
                            file_name=f"{text.id}-notes.md", mime="text/markdown",
                            help="Your marked passages and the conversation, as Markdown",
                            use_container_width=True)

# ------------------------------------------------------------------ reading pane

last_cited: set[str] = set()
for role, payload, _ in reversed(state.turns):
    if role == "assistant" and isinstance(payload, llm.Reply) and payload.segments:
        last_cited = {c.passage_id.strip().upper() for c in payload.citations}
        break

if focus:
    left = st.columns([1, 2.4, 1])[1]
    right = None
else:
    left, right = st.columns([1.05, 1], gap="large")

with left:
    st.markdown(ui.story_head_html(text.title, text.author, text.year, len(text.passages)),
                unsafe_allow_html=True)
    with st.container(height=680 if focus else 620, border=False):
        if study:
            # The study view stays exactly as participants saw it: text only.
            st.markdown("".join(ui.passage_html(p, p.id in last_cited) for p in text.passages),
                        unsafe_allow_html=True)
        else:
            for p in text.passages:
                marks = [m for m in state.marks if m.passage_id == p.id]
                c_text, c_menu = st.columns([0.93, 0.07], gap="small")
                c_text.markdown(ui.passage_html(p, p.id in last_cited, marks), unsafe_allow_html=True)
                with c_menu.popover("⋯", help=f"Mark or ask about {p.id}"):
                    st.caption(f"**{p.id}** · copy words from the passage and paste them here")
                    st.text_input("Words", key=f"q_{p.id}", label_visibility="collapsed",
                                  placeholder=f"Words from {p.id}…")
                    b1, b2, b3 = st.columns(3)
                    b1.button("Highlight", key=f"hl_{p.id}", on_click=on_mark, args=(p, "highlight"))
                    b2.button("Underline", key=f"ul_{p.id}", on_click=on_mark, args=(p, "underline"))
                    b3.button("Ask", key=f"ask_{p.id}", on_click=on_mark, args=(p, "ask"), type="primary",
                              help="Ask about these words (or the whole passage if empty)")
                    if state.get(f"err_{p.id}"):
                        st.caption(f":red[{state[f'err_{p.id}']}]")
                    for i, m in enumerate(state.marks):
                        if m.passage_id == p.id:
                            st.button(f"✕  “{m.quote[:40]}{'…' if len(m.quote) > 40 else ''}”",
                                      key=f"rm_{p.id}_{i}", on_click=on_unmark, args=(i,),
                                      help="Remove this mark")

# ------------------------------------------------------------------ conversation

prompt = None
if right is not None:
    with right:
        with st.container(height=520, border=False):
            if not state.turns:
                st.caption("Start anywhere: a line that puzzled you, a character you have an opinion about, "
                           "or just “Where should I start?”" if mode == COMPANION
                           else "Ask anything about the story.")
            for role, payload, checks in state.turns:
                avatar = ":material/menu_book:" if role == "assistant" else None
                with st.chat_message(role, avatar=avatar):
                    if role == "user" or isinstance(payload, str):
                        st.markdown(payload)
                    elif payload.segments is None:
                        st.markdown(payload.raw)
                    else:
                        st.markdown(ui.reply_html(payload, checks, links=not study), unsafe_allow_html=True)

        if state.ended:
            st.success("Session saved. Thank you!")
            st.stop()

        checking = False
        if not study:
            how = st.segmented_control("How", ["Discuss", "Check my reading"], default="Discuss",
                                       key="how", label_visibility="collapsed")
            checking = how == "Check my reading"
            if state.pending:
                c_quote, c_clear = st.columns([0.9, 0.1], vertical_alignment="center")
                c_quote.markdown(ui.pending_html(*state.pending), unsafe_allow_html=True)
                if c_clear.button("✕", key="clear_pending", help="Don't ask about this"):
                    state.pending = None
                    st.rerun()

        placeholder = ("Write a claim about the text, e.g. “Jim is the more selfless of the two”"
                       if checking else "Ask a question or share what you noticed…")
        limit_message = public_limit_reached()
        if limit_message:
            st.info(limit_message)
        prompt = st.chat_input(placeholder, disabled=bool(limit_message))
        if not study:
            writer = "Claude, an AI" if llm.BACKEND == "claude" else f"an AI model ({llm.MODEL}, run locally)"
            st.caption(f"This demo doesn't store your conversation. Replies are written by {writer}, "
                       "and every quote is checked against the text.")

        if study and st.button("End session"):
            if state.log:
                state.log.end()
            state.ended = True
            st.rerun()

if prompt:
    content = prompt
    if not study and checking:
        content = f"{CHECK_PREFIX} {content}"
    if state.pending:
        passage_id, quote = state.pending
        about = f"> “{quote}” ({passage_id})" if quote else f"> About {passage_id}"
        content = f"{about}\n\n{content}"
        state.pending = None

    log = get_log()
    if not study:
        daily_counter()["count"] += 1
    state.history.append({"role": "user", "content": content})
    state.turns.append(("user", content, []))
    log.add_user(content)

    with right, st.spinner("Reading…"):
        try:
            reply = llm.respond(mode, text, state.history, version)
        except (llm.LLMError, ValueError) as e:  # ValueError: malformed JSON from the model
            state.history.pop()  # let the reader retry the same message
            state.turns.append(("assistant", f"⚠️ {e}", []))
            log.add_event("error", message=str(e))
            st.rerun()

    checks = [check_citation(text, c.passage_id, c.quote) for c in reply.citations]
    state.history.append({"role": "assistant", "content": reply.raw})
    state.turns.append(("assistant", reply, checks))
    log.add_assistant(
        reply.raw,
        segments=[{"label": s.label, "content": s.content} for s in reply.segments] if reply.segments else None,
        question=reply.question,
        citations=[{"passage_id": r.passage_id, "quote": r.quote, "status": r.status, "found_in": r.found_in}
                   for r in checks],
        usage={"model": reply.model, "input_tokens": reply.input_tokens, "output_tokens": reply.output_tokens},
    )
    st.rerun()

# ------------------------------------------------------------------ study sidebar stats

if study:
    all_checks = [r for _, _, checks in state.turns for r in checks]
    rate = verification_rate(all_checks)
    with st.sidebar:
        st.divider()
        st.caption(f"Model: `{llm.MODEL}`")
        st.caption(f"Reader turns: {sum(1 for role, *_ in state.turns if role == 'user')}")
        st.caption("Citations verified: " + ("–" if rate is None else f"{rate:.0%} ({len(all_checks)})"))
        if state.log:
            st.caption(f"Log: `{state.log.path.name}`")
