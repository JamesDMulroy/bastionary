"""CLI groups trial, payment and offline send the right command and params."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "cli"))

from typer.testing import CliRunner  # noqa: E402

from bastionary_cli import licensing  # noqa: E402
from bastionary_cli.client import BastionaryError  # noqa: E402
from bastionary_cli.main import app  # noqa: E402

runner = CliRunner()


class FakeClient:
    def __init__(self, reply=None, error=None):
        self.calls = []
        self.reply = reply if reply is not None else {"ok": 1}
        self.error = error

    def execute(self, command, params=None):
        self.calls.append((command, params))
        if self.error:
            raise BastionaryError(self.error)
        return self.reply


@pytest.fixture
def fake(monkeypatch):
    client = FakeClient()
    monkeypatch.setattr(licensing, "_client", lambda: client)
    return client


@pytest.mark.parametrize("argv, command, params", [
    (["trial", "start", "myapp"], "TRIAL.CREATE", {"app_slug": "myapp", "tier": "trial", "days": 14}),
    (["trial", "start", "myapp", "--user", "u1", "--tier", "pro", "--days", "30"], "TRIAL.CREATE",
     {"app_slug": "myapp", "user_id": "u1", "tier": "pro", "days": 30}),
    (["trial", "status", "myapp"], "TRIAL.STATUS", {"app_slug": "myapp"}),
    (["trial", "status", "myapp", "--user", "u2"], "TRIAL.STATUS", {"app_slug": "myapp", "user_id": "u2"}),
    (["trial", "extend", "L1", "--days", "7"], "TRIAL.EXTEND", {"license_id": "L1", "days": 7}),
    (["payment", "providers"], "PAYMENT.PROVIDERS", {}),
    (["payment", "checkout", "stripe", "myapp", "--success", "https://a.test/ok",
      "--cancel", "https://a.test/no"], "PAYMENT.CHECKOUT",
     {"provider": "stripe", "app_slug": "myapp", "success_url": "https://a.test/ok",
      "cancel_url": "https://a.test/no", "tier": "standard"}),
    (["payment", "portal", "L1", "--return", "https://a.test/back"], "PAYMENT.PORTAL",
     {"license_id": "L1", "return_url": "https://a.test/back"}),
    (["payment", "refund", "L1"], "PAYMENT.REFUND", {"license_id": "L1"}),
    (["payment", "cancel", "L1"], "PAYMENT.CANCEL", {"license_id": "L1"}),
    (["offline", "activate", "KEY-1", "fp1"], "LICENSE.ACTIVATE_OFFLINE",
     {"key": "KEY-1", "machine_fingerprint": "fp1"}),
    (["offline", "activate", "KEY-1", "fp1", "--grace-days", "5"], "LICENSE.ACTIVATE_OFFLINE",
     {"key": "KEY-1", "machine_fingerprint": "fp1", "grace_days": 5}),
    (["offline", "deactivate", "KEY-1", "fp1"], "LICENSE.DEACTIVATE_OFFLINE",
     {"key": "KEY-1", "machine_fingerprint": "fp1"}),
])
def test_command_and_params(fake, argv, command, params):
    res = runner.invoke(app, argv)
    assert res.exit_code == 0, res.output
    assert fake.calls == [(command, params)]


def test_activate_writes_the_licence_file(monkeypatch, tmp_path):
    client = FakeClient(reply={"license_file": {"content": "SIGNED", "filename": "KEY-1.lic"}})
    monkeypatch.setattr(licensing, "_client", lambda: client)
    out = tmp_path / "x.lic"
    res = runner.invoke(app, ["offline", "activate", "KEY-1", "fp1", "--out", str(out)])
    assert res.exit_code == 0, res.output
    assert out.read_text(encoding="utf-8") == "SIGNED"


def test_verify_reads_the_file(fake, tmp_path):
    f = tmp_path / "a.lic"
    f.write_text("SIGNED", encoding="utf-8")
    res = runner.invoke(app, ["offline", "verify", str(f), "--fingerprint", "fp1"])
    assert res.exit_code == 0, res.output
    assert fake.calls == [("LICENSE.VERIFY_OFFLINE", {"content": "SIGNED", "machine_fingerprint": "fp1"})]


def test_verify_refuses_a_missing_file(fake, tmp_path):
    res = runner.invoke(app, ["offline", "verify", str(tmp_path / "none.lic")])
    assert res.exit_code != 0
    assert fake.calls == []


def test_server_error_exits_nonzero(monkeypatch):
    monkeypatch.setattr(licensing, "_client", lambda: FakeClient(error="Not found"))
    res = runner.invoke(app, ["payment", "refund", "L9"])
    assert res.exit_code == 1
    assert "Not found" in res.output


def test_result_is_printed_as_json(monkeypatch):
    monkeypatch.setattr(licensing, "_client", lambda: FakeClient(reply={"days_left": 3}))
    res = runner.invoke(app, ["trial", "status", "myapp"])
    assert json.loads(res.output) == {"days_left": 3}
