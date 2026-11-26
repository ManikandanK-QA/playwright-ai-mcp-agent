from __future__ import annotations

import os
import re
from dataclasses import dataclass

PATTERNS = (
    re.compile(r"sk-[A-Za-z0-9_-]{8,}"),
    re.compile(r"(?i)bearer\s+[A-Za-z0-9._-]{8,}"),
    re.compile(r"(?i)(api[_-]?key|token|password)\s*[:=]\s*[^\s,;]+"),
)

SECRET_ENV_NAMES = (
    "LLM_API_KEY",
    "OPENAI_API_KEY",
    "ANTHROPIC_API_KEY",
    "TELEGRAM_BOT_TOKEN",
    "GITHUB_TOKEN",
)


@dataclass(frozen=True)
class Redactor:
    extra_secrets: tuple[str, ...] = ()

    @classmethod
    def from_env(cls) -> Redactor:
        secrets = tuple(value for name in SECRET_ENV_NAMES if (value := os.getenv(name)))
        return cls(extra_secrets=secrets)

    def redact(self, text: str) -> str:
        result = text
        for secret in self.extra_secrets:
            if secret:
                result = result.replace(secret, "[REDACTED]")
        for pattern in PATTERNS:
            result = pattern.sub("[REDACTED]", result)
        return result
