"""Integration: health and session endpoints."""

from __future__ import annotations

import uuid

from fastapi.testclient import TestClient


def test_health_returns_ok(client: TestClient):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_health_exposes_no_secrets(client: TestClient):
    body = client.get("/health").text
    assert "gsk_" not in body
    assert "api_key" not in body.lower()
    assert "groq" not in body.lower()


def test_create_session_returns_uuid(client: TestClient):
    response = client.post("/sessions")
    assert response.status_code == 201
    session_id = response.json()["session_id"]
    uuid.UUID(session_id)  # valid UUID


def test_sessions_are_unique(client: TestClient):
    first = client.post("/sessions").json()["session_id"]
    second = client.post("/sessions").json()["session_id"]
    assert first != second


def test_delete_existing_session(client: TestClient):
    session_id = client.post("/sessions").json()["session_id"]
    response = client.delete(f"/sessions/{session_id}")
    assert response.status_code == 200
    assert response.json() == {"status": "deleted", "session_id": session_id}
    # second delete → not found
    assert client.delete(f"/sessions/{session_id}").status_code == 404


def test_delete_unknown_session_returns_404(client: TestClient):
    response = client.delete(f"/sessions/{uuid.uuid4()}")
    assert response.status_code == 404
    assert response.json()["code"] == "session_not_found"


def test_delete_malformed_session_returns_422(client: TestClient):
    response = client.delete("/sessions/not-a-uuid")
    assert response.status_code == 422
    assert response.json()["code"] == "invalid_session_id"
