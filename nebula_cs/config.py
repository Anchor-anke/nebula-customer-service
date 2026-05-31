from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


def _default_demo_dir() -> Path:
    return Path(__file__).resolve().parent.parent / "data" / "demo"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    nebula_host: str = Field(default="127.0.0.1", alias="NEBULA_HOST")
    nebula_port: int = Field(default=8765, alias="NEBULA_PORT")
    # 文本：DeepSeek（优先）；未配置时回退 LLM_* 或 fake
    deepseek_api_key: str | None = Field(default=None, alias="DEEPSEEK_API_KEY")
    deepseek_api_base: str = Field(default="https://api.deepseek.com", alias="DEEPSEEK_API_BASE")
    deepseek_model: str = Field(default="deepseek-chat", alias="DEEPSEEK_MODEL")
    # 图片：智谱 GLM-4V-Flash
    glm_vision_api_key: str | None = Field(default=None, alias="GLM_VISION_API_KEY")
    glm_vision_api_base: str = Field(
        default="https://open.bigmodel.cn/api/paas/v4",
        alias="GLM_VISION_API_BASE",
    )
    glm_vision_model: str = Field(default="glm-4v-flash", alias="GLM_VISION_MODEL")
    # 兼容旧变量名
    llm_api_base: str = Field(default="https://api.openai.com/v1", alias="LLM_API_BASE")
    llm_api_key: str | None = Field(default=None, alias="LLM_API_KEY")
    llm_model: str = Field(default="gpt-4o-mini", alias="LLM_MODEL")
    image_max_bytes: int = Field(default=4 * 1024 * 1024, alias="NEBULA_IMAGE_MAX_BYTES")
    nebula_human_handoff_enabled: bool = Field(default=False, alias="NEBULA_HUMAN_HANDOFF_ENABLED")
    nebula_think_min_ms: int = Field(default=10000, alias="NEBULA_THINK_MIN_MS")
    nebula_think_max_ms: int = Field(default=20000, alias="NEBULA_THINK_MAX_MS")
    nebula_user_debounce_ms: int = Field(default=1500, alias="NEBULA_USER_DEBOUNCE_MS")
    nebula_chunk_delay_min_ms: int = Field(default=600, alias="NEBULA_CHUNK_DELAY_MIN_MS")
    nebula_chunk_delay_max_ms: int = Field(default=1400, alias="NEBULA_CHUNK_DELAY_MAX_MS")
    nebula_max_chunks: int = Field(default=12, alias="NEBULA_MAX_CHUNKS")
    nebula_demo_data_dir: Path = Field(
        default_factory=_default_demo_dir,
        alias="NEBULA_DEMO_DATA_DIR",
    )
    sessions_dir: Path = Field(
        default_factory=lambda: Path(__file__).resolve().parent.parent / "data" / "sessions",
        alias="NEBULA_SESSIONS_DIR",
    )
    archive_dir: Path = Field(
        default_factory=lambda: Path(__file__).resolve().parent.parent / "data" / "archive",
        alias="NEBULA_ARCHIVE_DIR",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()


def resolve_text_api(settings: Settings) -> tuple[str | None, str, str]:
    """返回 (api_key, api_base, model)。"""
    key = settings.deepseek_api_key or settings.llm_api_key
    if settings.deepseek_api_key:
        return key, settings.deepseek_api_base.rstrip("/") + "/v1", settings.deepseek_model
    if settings.llm_api_key:
        return key, settings.llm_api_base.rstrip("/"), settings.llm_model
    return None, settings.deepseek_api_base.rstrip("/") + "/v1", settings.deepseek_model
