"""Chat message schemas (WebSocket inbound payload)."""

from __future__ import annotations

from pydantic import BaseModel, Field, field_validator


class ChatMessageIn(BaseModel):
    """Inbound WebSocket payload — the documented original format:

    ``{"message": "How do I fix this bug?"}``
    """

    message: str = Field(min_length=1, max_length=4000)

    @field_validator("message")
    @classmethod
    def strip_message(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("message must not be blank")
        return stripped
