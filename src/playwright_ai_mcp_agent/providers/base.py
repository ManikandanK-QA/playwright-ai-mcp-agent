from __future__ import annotations

from typing import ClassVar, Protocol


class LLMProvider(Protocol):
    name: ClassVar[str]

    def plan(self, goal: str) -> dict[str, object]:
        """Return untrusted structured data that must still pass schema validation."""
        ...
