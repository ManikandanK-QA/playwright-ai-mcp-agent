from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ARTIFACTS = ROOT / "artifacts"
PROPOSALS = ARTIFACTS / "proposals"
REPORTS = ARTIFACTS / "reports"
APPROVED = ROOT / "scenarios" / "approved"


class ConfigError(RuntimeError):
    """Raised when environment configuration is internally inconsistent."""


@dataclass(frozen=True)
class Settings:
    ai_enabled: bool = False
    provider: str = "mock"
    llm_base_url: str = "https://api.openai.com/v1"
    llm_model: str = "gpt-4o-mini"
    llm_timeout_seconds: float = 20.0
    api_key: str | None = field(default=None, repr=False)
    demo_host: str = "127.0.0.1"
    demo_port: int = 8765

    @classmethod
    def from_env(cls) -> Settings:
        ai_enabled = os.getenv("AI_ENABLED", "false").strip().lower() in {
            "1",
            "true",
            "yes",
            "on",
        }
        provider = os.getenv("LLM_PROVIDER", "mock").strip().lower()
        api_key = os.getenv("LLM_API_KEY") or os.getenv("OPENAI_API_KEY")
        settings = cls(
            ai_enabled=ai_enabled,
            provider=provider,
            llm_base_url=os.getenv("LLM_BASE_URL", "https://api.openai.com/v1"),
            llm_model=os.getenv("LLM_MODEL", "gpt-4o-mini"),
            llm_timeout_seconds=float(os.getenv("LLM_TIMEOUT_SECONDS", "20")),
            api_key=api_key,
            demo_host=os.getenv("DEMO_HOST", "127.0.0.1"),
            demo_port=int(os.getenv("DEMO_PORT", "8765")),
        )
        settings.validate()
        return settings

    def validate(self) -> None:
        if self.provider not in {"mock", "openai-compatible"}:
            raise ConfigError(f"Unsupported LLM_PROVIDER: {self.provider}")
        if self.ai_enabled and self.provider == "openai-compatible" and not self.api_key:
            raise ConfigError(
                "AI_ENABLED=true with LLM_PROVIDER=openai-compatible requires LLM_API_KEY "
                "(or OPENAI_API_KEY). The key must come from the environment, never a file."
            )
        if self.llm_timeout_seconds <= 0:
            raise ConfigError("LLM_TIMEOUT_SECONDS must be positive")
        if not 1 <= self.demo_port <= 65535:
            raise ConfigError("DEMO_PORT must be a valid TCP port")

    @property
    def demo_url(self) -> str:
        return f"http://{self.demo_host}:{self.demo_port}"
