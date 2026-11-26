from __future__ import annotations

import pytest

from playwright_ai_mcp_agent.config import ConfigError, Settings

ENV_KEYS = (
    "AI_ENABLED",
    "LLM_PROVIDER",
    "LLM_API_KEY",
    "OPENAI_API_KEY",
    "LLM_BASE_URL",
    "LLM_MODEL",
    "LLM_TIMEOUT_SECONDS",
    "DEMO_HOST",
    "DEMO_PORT",
)


def clear_provider_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for key in ENV_KEYS:
        monkeypatch.delenv(key, raising=False)


@pytest.mark.unit
def test_default_settings_work_offline(monkeypatch: pytest.MonkeyPatch) -> None:
    clear_provider_env(monkeypatch)
    settings = Settings.from_env()
    assert settings.ai_enabled is False
    assert settings.provider == "mock"
    assert settings.api_key is None
    assert settings.demo_url == "http://127.0.0.1:8765"


@pytest.mark.unit
def test_real_provider_requires_opt_in_and_environment_key(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    clear_provider_env(monkeypatch)
    monkeypatch.setenv("AI_ENABLED", "true")
    monkeypatch.setenv("LLM_PROVIDER", "openai-compatible")
    with pytest.raises(ConfigError, match="requires LLM_API_KEY"):
        Settings.from_env()

    monkeypatch.setenv("LLM_API_KEY", "local-test-key")
    settings = Settings.from_env()
    assert settings.api_key == "local-test-key"
    assert settings.provider == "openai-compatible"


@pytest.mark.unit
def test_invalid_provider_and_timeout_are_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    clear_provider_env(monkeypatch)
    monkeypatch.setenv("LLM_PROVIDER", "shell")
    with pytest.raises(ConfigError, match="Unsupported LLM_PROVIDER"):
        Settings.from_env()

    monkeypatch.setenv("LLM_PROVIDER", "mock")
    monkeypatch.setenv("LLM_TIMEOUT_SECONDS", "0")
    with pytest.raises(ConfigError, match="must be positive"):
        Settings.from_env()
