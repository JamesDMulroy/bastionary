"""SmsProvider interface and shared types."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, ClassVar


@dataclass
class SmsResult:
    success: bool
    provider: str
    message_id: str = ""
    error: str = ""
    raw: dict[str, Any] = field(default_factory=dict)


class SmsProvider(ABC):
    name: ClassVar[str] = ""
    display_name: ClassVar[str] = ""

    @abstractmethod
    def is_available(self) -> bool:
        ...

    @abstractmethod
    async def send(self, *, to: str, message: str, sender: str | None = None) -> SmsResult:
        ...
