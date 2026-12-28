"""Persistent CLI config — stored in the OS user config dir."""

from __future__ import annotations

import json
import logging
from dataclasses import asdict, dataclass, field
from pathlib import Path

from platformdirs import user_config_dir

CONFIG_DIR = Path(user_config_dir("bastionary", "bastionary"))
CONFIG_FILE = CONFIG_DIR / "config.json"


@dataclass
class CliConfig:
    api_url: str = "http://localhost:8400"
    access_token: str | None = None
    refresh_token: str | None = None
    user_email: str | None = None
    profiles: dict = field(default_factory=dict)
    active_profile: str = "default"

    @classmethod
    def load(cls) -> CliConfig:
        if not CONFIG_FILE.exists():
            return cls()
        try:
            data = json.loads(CONFIG_FILE.read_text("utf-8"))
            return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})
        except Exception:
            return cls()

    def save(self) -> None:
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        CONFIG_FILE.write_text(json.dumps(asdict(self), indent=2), encoding="utf-8")
        try:
            CONFIG_FILE.chmod(0o600)
        except Exception:
            logging.getLogger(__name__).debug("ignored error", exc_info=True)

    def clear_auth(self) -> None:
        self.access_token = None
        self.refresh_token = None
        self.user_email = None
        self.save()
