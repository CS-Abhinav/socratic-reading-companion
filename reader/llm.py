"""Calling the model.

`respond()` takes the mode, the text and the chat history and returns a
`Reply`. In companion mode the reply is structured (labelled segments with
citations) using the API's JSON-schema structured outputs, so we never have to
scrape citations out of free text. In baseline mode it is plain text.

The API key is read from the environment (ANTHROPIC_API_KEY) by the SDK; it is
never stored in code. Set READER_FAKE_LLM=1 to run the app with canned replies
and no key (useful for UI work and tests).
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field

from reader.prompts import COMPANION, READER, schema_for, system_prompt
from reader.texts import Text

MODEL = os.environ.get("READER_MODEL", "claude-opus-5-5")
EFFORT = os.environ.get("READER_EFFORT", "low")  # chat-style turns; raise if quality suffers


@dataclass
class Citation:
    passage_id: str
    quote: str


@dataclass
class Segment:
    label: str  # text_says | interpretation | speculation
    content: str
    citations: list[Citation] = field(default_factory=list)


@dataclass
class Reply:
    raw: str  # exactly what goes back into the history as the assistant turn
    segments: list[Segment] | None = None  # companion only
    question: str | None = None  # companion only
    model: str = MODEL
    input_tokens: int = 0
    output_tokens: int = 0

    @property
    def citations(self) -> list[Citation]:
        return [c for s in self.segments or [] for c in s.citations]


class LLMError(Exception):
    pass


def parse_companion(raw: str) -> Reply:
    data = json.loads(raw)
    segments = [
        Segment(
            label=s["label"],
            content=s["content"],
            citations=[Citation(c["passage_id"], c["quote"]) for c in s.get("citations", [])],
        )
        for s in data["segments"]
    ]
    return Reply(raw=raw, segments=segments, question=data.get("question") or None)


def respond(mode: str, text: Text, history: list[dict], version: str = READER) -> Reply:
    """history: [{"role": "user"|"assistant", "content": str}, ...], ending with the user turn.
    version: "study" (frozen Phase 1 prompt) or "reader" (public)."""
    if os.environ.get("READER_FAKE_LLM") == "1":
        return _fake_reply(mode, text)

    import anthropic  # imported here so tests and fake mode don't need a key

    client = anthropic.Anthropic()
    request = dict(
        model=MODEL,
        max_tokens=16000,
        # The system prompt holds the whole story and never changes within a
        # session, so cache it: later turns re-read it at a fraction of the cost.
        system=[{"type": "text", "text": system_prompt(mode, text, version),
                 "cache_control": {"type": "ephemeral"}}],
        messages=history,
        output_config={"effort": EFFORT},
        # If the model declines a request, retry it on a fallback model server-side.
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
    )
    if mode == COMPANION:
        request["output_config"]["format"] = {"type": "json_schema", "schema": schema_for(version)}

    try:
        response = client.beta.messages.create(**request)
    except anthropic.AuthenticationError as e:
        raise LLMError("No valid API key. Set ANTHROPIC_API_KEY.") from e
    except anthropic.RateLimitError as e:
        raise LLMError("Rate limited by the API. Wait a moment and try again.") from e
    except anthropic.APIStatusError as e:
        raise LLMError(f"API error {e.status_code}: {e.message}") from e
    except anthropic.APIConnectionError as e:
        raise LLMError("Could not reach the API. Check your connection.") from e

    if response.stop_reason == "refusal":
        raise LLMError("The model declined to answer that. Try rephrasing.")
    if response.stop_reason == "max_tokens":
        raise LLMError("The reply was cut off. Try a narrower question.")

    raw = "".join(b.text for b in response.content if b.type == "text").strip()
    reply = parse_companion(raw) if mode == COMPANION else Reply(raw=raw)
    reply.model = response.model
    reply.input_tokens = response.usage.input_tokens
    reply.output_tokens = response.usage.output_tokens
    return reply


def _fake_reply(mode: str, text: Text) -> Reply:
    first = text.passages[0]
    quote = " ".join(first.text.split()[:8])
    if mode != COMPANION:
        return Reply(raw=f"(offline demo) The story opens: \"{quote}...\"", model="fake")
    raw = json.dumps({
        "segments": [
            {"label": "text_says", "content": "The story opens with a precise, almost bookkeeping detail.",
             "citations": [{"passage_id": first.id, "quote": quote}]},
            {"label": "interpretation", "content": "Opening on exact amounts may signal how tight things are.",
             "citations": [{"passage_id": first.id, "quote": "an invented quote to show a failed check"}]},
            {"label": "context", "content": "(offline demo) Context segments carry outside facts.",
             "citations": []},
        ],
        "question": f"Look again at {first.id}: why do you think the narrator repeats that detail?",
    })
    reply = parse_companion(raw)
    reply.model = "fake"
    return reply
