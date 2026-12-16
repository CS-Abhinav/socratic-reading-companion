"""Session logging to JSON, one file per session.

What is recorded (participants are told this before they start):
anonymous participant ID, mode, text, every message with a timestamp, the
model's citations and whether each verified. No names, emails or IP addresses.

The file is rewritten after every turn, so a crashed or abandoned session
still leaves a usable log.
"""

from __future__ import annotations

import json
import os
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path

LOG_DIR = Path(os.environ.get("READER_LOG_DIR", Path(__file__).resolve().parent.parent / "logs"))


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@dataclass
class SessionLog:
    participant_id: str
    mode: str
    text_id: str
    model: str
    session_id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    started_at: str = field(default_factory=now)
    ended_at: str | None = None
    messages: list[dict] = field(default_factory=list)

    @property
    def path(self) -> Path:
        return LOG_DIR / f"{self.participant_id}_{self.mode}_{self.text_id}_{self.session_id}.json"

    def add_user(self, content: str) -> None:
        self.messages.append({"role": "user", "content": content, "timestamp": now()})
        self.save()

    def add_assistant(self, content: str, segments: list[dict] | None = None,
                      question: str | None = None, citations: list[dict] | None = None,
                      usage: dict | None = None) -> None:
        self.messages.append({
            "role": "assistant", "content": content, "timestamp": now(),
            "segments": segments, "question": question,
            "citations": citations or [], "usage": usage,
        })
        self.save()

    def add_event(self, name: str, **data) -> None:
        """Non-message events, e.g. a citation click or an API error."""
        self.messages.append({"role": "event", "name": name, "timestamp": now(), **data})
        self.save()

    def end(self) -> None:
        self.ended_at = now()
        self.save()

    def save(self) -> None:
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(asdict(self), indent=2, ensure_ascii=False), encoding="utf-8")
        tmp.replace(self.path)  # atomic: a reader never sees a half-written file


class NullLog(SessionLog):
    """Same interface, writes nothing: used for public visitors, whose
    conversations are not stored."""

    def save(self) -> None:
        pass


def load(path: Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))
