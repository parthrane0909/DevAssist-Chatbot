"""WebSocket event payloads.

The documented event shapes are preserved exactly:

* token:   ``{"token": "...", "status": "streaming"}``
* done:    ``{"status": "done"}``

Additive events (documented as recommended fills):

* started: ``{"status": "started"}``
* error:   ``{"status": "error", "message": "..."}``
"""

from __future__ import annotations

from pydantic import BaseModel


class TokenEvent(BaseModel):
    token: str
    status: str = "streaming"


class StatusEvent(BaseModel):
    status: str
    message: str | None = None


def started_event() -> dict:
    return StatusEvent(status="started").model_dump(exclude_none=True)


def token_event(token: str) -> dict:
    return TokenEvent(token=token).model_dump()


def done_event() -> dict:
    return StatusEvent(status="done").model_dump(exclude_none=True)


def error_event(message: str) -> dict:
    return StatusEvent(status="error", message=message).model_dump(exclude_none=True)
