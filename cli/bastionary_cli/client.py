"""Thin async/sync HTTP client around the Bastionary Command-Code API."""

from __future__ import annotations

from typing import Any

import httpx

from bastionary_cli.config import CliConfig


class BastionaryError(Exception):
    pass


class Client:
    def __init__(self, cfg: CliConfig):
        self.cfg = cfg
        self.base = cfg.api_url.rstrip("/")

    def _headers(self) -> dict[str, str]:
        h = {"Content-Type": "application/json"}
        if self.cfg.access_token:
            h["Authorization"] = f"Bearer {self.cfg.access_token}"
        return h

    def execute(self, command: str, params: dict[str, Any] | None = None) -> dict:
        url = f"{self.base}/api/v1/execute"
        payload = {"command": command, "params": params or {}}
        try:
            resp = httpx.post(url, json=payload, headers=self._headers(), timeout=30.0)
        except httpx.RequestError as e:
            raise BastionaryError(f"network error: {e}") from e
        if resp.status_code == 401:
            raise BastionaryError("unauthorized — run `bastionary login`")
        try:
            data = resp.json()
        except Exception:
            raise BastionaryError(f"non-JSON response (status {resp.status_code}): {resp.text[:200]}")
        if resp.status_code >= 400 or data.get("success") is False:
            err = data.get("error") or data.get("detail") or resp.text
            raise BastionaryError(str(err))
        return data

    def list_commands(self) -> dict:
        """The server's command manifest: GET /api/v1/commands."""
        url = f"{self.base}/api/v1/commands"
        try:
            resp = httpx.get(url, headers=self._headers(), timeout=30.0)
        except httpx.RequestError as e:
            raise BastionaryError(f"network error: {e}") from e
        if resp.status_code == 401:
            raise BastionaryError("unauthorized — run `bastionary login`")
        if resp.status_code >= 400:
            raise BastionaryError(f"status {resp.status_code}: {resp.text[:200]}")
        return resp.json()

    def login(self, email: str, password: str) -> dict:
        url = f"{self.base}/api/auth/login"
        try:
            resp = httpx.post(url, json={"email": email, "password": password}, timeout=30.0)
        except httpx.RequestError as e:
            raise BastionaryError(f"network error: {e}") from e
        if resp.status_code >= 400:
            try:
                err = resp.json().get("detail") or resp.text
            except Exception:
                err = resp.text
            raise BastionaryError(f"login failed: {err}")
        return resp.json()

    def health(self) -> dict:
        try:
            resp = httpx.get(f"{self.base}/health", timeout=10.0)
            return resp.json() if resp.status_code == 200 else {"status": "unreachable", "code": resp.status_code}
        except Exception as e:
            return {"status": "error", "error": str(e)}
