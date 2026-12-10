"""Email provider abstraction — async multi-provider dispatch.

Separate from the legacy `services/email_sender.py` (sync SMTP + templates).
This module is the future-facing async API used by the new multi-PSP router.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass
class EmailResult:
    success: bool
    provider: str
    message_id: str | None = None
    error: str | None = None
    raw: dict[str, Any] = field(default_factory=dict)


class EmailProvider(ABC):
    name: str = ""
    display_name: str = ""

    @abstractmethod
    def is_available(self) -> bool: ...

    @abstractmethod
    async def send(
        self,
        *,
        to: str,
        subject: str,
        html: str,
        text: str | None = None,
        from_addr: str | None = None,
        reply_to: str | None = None,
    ) -> EmailResult: ...
