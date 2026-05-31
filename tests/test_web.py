from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from nebula_cs.config import get_settings
from nebula_cs.web.app import app


@pytest.fixture()
def client(monkeypatch: pytest.MonkeyPatch, tmp_path) -> TestClient:
    monkeypatch.setenv("NEBULA_DEMO_DATA_DIR", str(tmp_path / "demo"))
    monkeypatch.setenv("NEBULA_SESSIONS_DIR", str(tmp_path / "sessions"))
    monkeypatch.setenv("NEBULA_ARCHIVE_DIR", str(tmp_path / "archive"))
    monkeypatch.setenv("NEBULA_THINK_MIN_MS", "0")
    monkeypatch.setenv("NEBULA_THINK_MAX_MS", "0")
    monkeypatch.setenv("NEBULA_CHUNK_DELAY_MIN_MS", "0")
    monkeypatch.setenv("NEBULA_CHUNK_DELAY_MAX_MS", "0")
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    get_settings.cache_clear()
    with TestClient(app) as c:
        yield c
    get_settings.cache_clear()


def test_api_chat_one_round(client: TestClient) -> None:
    r = client.post("/api/sessions")
    assert r.status_code == 200
    sid = r.json()["session_id"]

    r2 = client.post(
        f"/api/sessions/{sid}/messages",
        json={"content": "几天内可以退货？"},
    )
    assert r2.status_code == 200
    body = r2.json()
    assert body["chunks"]
    assert any("7" in ch or "天" in ch for ch in body["chunks"])
