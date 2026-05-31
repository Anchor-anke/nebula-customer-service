from __future__ import annotations

from pathlib import Path

import pytest

from nebula_cs.config import Settings, get_settings


@pytest.fixture(autouse=True)
def _reset_settings_cache() -> None:
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.fixture()
def settings(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Settings:
    demo = tmp_path / "demo"
    sess = tmp_path / "sessions"
    arch = tmp_path / "archive"
    monkeypatch.setenv("NEBULA_DEMO_DATA_DIR", str(demo))
    monkeypatch.setenv("NEBULA_SESSIONS_DIR", str(sess))
    monkeypatch.setenv("NEBULA_ARCHIVE_DIR", str(arch))
    monkeypatch.setenv("NEBULA_THINK_MIN_MS", "0")
    monkeypatch.setenv("NEBULA_THINK_MAX_MS", "0")
    monkeypatch.setenv("NEBULA_USER_DEBOUNCE_MS", "0")
    monkeypatch.setenv("NEBULA_CHUNK_DELAY_MIN_MS", "0")
    monkeypatch.setenv("NEBULA_CHUNK_DELAY_MAX_MS", "0")
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    get_settings.cache_clear()
    return get_settings()
