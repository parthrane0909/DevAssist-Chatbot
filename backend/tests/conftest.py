"""Shared pytest fixtures.

External AI is always mocked here: no test ever makes a paid Groq call.
"""

from __future__ import annotations

import io
import os
import uuid

import pymupdf
import pytest
from fastapi.testclient import TestClient

# Force mock mode for the whole test session BEFORE importing app.main —
# `app.main` builds a module-level `app = create_app()` at import time, so
# setting env here guarantees test isolation "even if a developer's local
# .env configures the live provider" (process env beats `.env` in pydantic).
os.environ["LLM_PROVIDER"] = "mock"
os.environ.setdefault("APP_ENV", "test")

from app.core.config import Settings
from app.core.state import AppState
from app.main import create_app
from app.services.llm_service import MockLLMService


def make_settings(**overrides) -> Settings:
    """Build isolated settings that ignore any local .env file."""
    values: dict = {"llm_provider": "mock", "_env_file": None}
    values.update(overrides)
    return Settings(**values)


def make_pdf_with_text(text: str, pages: int = 1) -> bytes:
    """Generate a small, valid PDF containing ``text``."""
    document = pymupdf.open()
    for _ in range(pages):
        page = document.new_page()
        page.insert_text((72, 72), text)
    data = document.tobytes()
    document.close()
    return data


@pytest.fixture()
def settings() -> Settings:
    return make_settings()


@pytest.fixture()
def llm() -> MockLLMService:
    return MockLLMService()


@pytest.fixture()
def app(settings: Settings, llm: MockLLMService):
    return create_app(settings, llm_service=llm)


@pytest.fixture()
def client(app) -> TestClient:
    return TestClient(app, raise_server_exceptions=True)


@pytest.fixture()
def state(app) -> AppState:
    return app.state.devassist


@pytest.fixture()
def session_id(client: TestClient) -> str:
    response = client.post("/sessions")
    assert response.status_code == 201
    return response.json()["session_id"]


@pytest.fixture()
def other_session_id(client: TestClient) -> str:
    response = client.post("/sessions")
    assert response.status_code == 201
    return response.json()["session_id"]


def upload(
    client: TestClient,
    session_id: str,
    filename: str,
    content: bytes,
    content_type: str = "application/octet-stream",
):
    """POST a file to /upload with the given session."""
    return client.post(
        "/upload",
        files={"file": (filename, content, content_type)},
        data={"session_id": session_id},
    )


def new_uuid() -> str:
    return str(uuid.uuid4())


def pdf_bytes(text: str, pages: int = 1) -> bytes:
    return make_pdf_with_text(text, pages)


def file_stream(data: bytes) -> io.BytesIO:
    return io.BytesIO(data)
