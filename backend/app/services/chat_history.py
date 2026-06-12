"""
In-memory chat session history store.
Maps session_id → list of (role, content) tuples.
"""
from collections import defaultdict
from typing import TypedDict

_sessions: dict[str, list] = defaultdict(list)

MAX_HISTORY = 20  # messages to keep per session


class Message(TypedDict):
    role: str   # "user" | "assistant"
    content: str


def add_message(session_id: str, role: str, content: str) -> None:
    history = _sessions[session_id]
    history.append({"role": role, "content": content})
    # trim to max
    if len(history) > MAX_HISTORY:
        _sessions[session_id] = history[-MAX_HISTORY:]


def get_history(session_id: str) -> list[Message]:
    return list(_sessions[session_id])


def clear_session(session_id: str) -> None:
    _sessions.pop(session_id, None)
