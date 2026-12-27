"""CLI groups for trials, payments, and offline licensing."""

import json
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console

from bastionary_cli.client import BastionaryError, Client
from bastionary_cli.config import CliConfig

console = Console()


def _client() -> Client:
    return Client(CliConfig.load())


def _run(command: str, params: dict) -> dict:
    try:
        data = _client().execute(command, params)
    except BastionaryError as e:
        console.print(f"[red]✗[/] {e}")
        raise typer.Exit(1)
    console.print_json(json.dumps(data, default=str))
    return data


trial_app = typer.Typer(help="Manage trial licenses.")


@trial_app.command("start")
def trial_start(
    app: str = typer.Argument(..., help="Application slug."),
    user: Optional[str] = typer.Option(None, "--user", help="User ID."),
    tier: str = typer.Option("trial", "--tier", help="License tier."),
    days: int = typer.Option(14, "--days", help="Trial duration in days."),
):
    """Start a trial license."""
    params = {"app_slug": app, "tier": tier, "days": days}
    if user is not None:
        params["user_id"] = user
    _run("TRIAL.CREATE", params)


@trial_app.command("status")
def trial_status(
    app: str = typer.Argument(..., help="Application slug."),
    user: Optional[str] = typer.Option(None, "--user", help="User ID."),
):
    """Show trial license status."""
    params = {"app_slug": app}
    if user is not None:
        params["user_id"] = user
    _run("TRIAL.STATUS", params)


@trial_app.command("extend")
def trial_extend(
    license_id: str = typer.Argument(..., help="License ID."),
    days: int = typer.Option(14, "--days", help="Additional days."),
):
    """Extend a trial license."""
    _run("TRIAL.EXTEND", {"license_id": license_id, "days": days})


payment_app = typer.Typer(help="Manage payments and billing.")


@payment_app.command("providers")
def payment_providers():
    """List available payment providers."""
    _run("PAYMENT.PROVIDERS", {})


@payment_app.command("checkout")
def payment_checkout(
    provider: str = typer.Argument(..., help="Payment provider."),
    app: str = typer.Argument(..., help="Application slug."),
    success: str = typer.Option(..., "--success", help="Success redirect URL."),
    cancel: str = typer.Option(..., "--cancel", help="Cancel redirect URL."),
    tier: str = typer.Option("standard", "--tier", help="License tier."),
):
    """Create a payment checkout session."""
    _run(
        "PAYMENT.CHECKOUT",
        {
            "provider": provider,
            "app_slug": app,
            "success_url": success,
            "cancel_url": cancel,
            "tier": tier,
        },
    )


@payment_app.command("portal")
def payment_portal(
    license_id: str = typer.Argument(..., help="License ID."),
    return_url: str = typer.Option(..., "--return", help="Return URL."),
):
    """Open the billing portal for a license."""
    _run("PAYMENT.PORTAL", {"license_id": license_id, "return_url": return_url})


@payment_app.command("refund")
def payment_refund(license_id: str = typer.Argument(..., help="License ID.")):
    """Refund a license payment."""
    _run("PAYMENT.REFUND", {"license_id": license_id})


@payment_app.command("cancel")
def payment_cancel(license_id: str = typer.Argument(..., help="License ID.")):
    """Cancel a license subscription."""
    _run("PAYMENT.CANCEL", {"license_id": license_id})


offline_app = typer.Typer(help="Manage offline licenses.")


@offline_app.command("activate")
def offline_activate(
    key: str = typer.Argument(..., help="License key."),
    fingerprint: str = typer.Argument(..., help="Machine fingerprint."),
    grace_days: Optional[int] = typer.Option(None, "--grace-days", help="Offline grace period."),
    out: Optional[Path] = typer.Option(None, "--out", help="License file to write."),
):
    """Activate a license for offline use."""
    params = {"key": key, "machine_fingerprint": fingerprint}
    if grace_days is not None:
        params["grace_days"] = grace_days
    result = _run("LICENSE.ACTIVATE_OFFLINE", params)
    if out is not None:
        out.write_text(result["license_file"]["content"], encoding="utf-8")
        console.print(f"Wrote {out}")


@offline_app.command("deactivate")
def offline_deactivate(
    key: str = typer.Argument(..., help="License key."),
    fingerprint: str = typer.Argument(..., help="Machine fingerprint."),
):
    """Deactivate an offline license."""
    _run("LICENSE.DEACTIVATE_OFFLINE", {"key": key, "machine_fingerprint": fingerprint})


@offline_app.command("verify")
def offline_verify(
    file: Path = typer.Argument(..., help="Offline license file."),
    fingerprint: Optional[str] = typer.Option(None, "--fingerprint", help="Machine fingerprint."),
):
    """Verify an offline license file."""
    try:
        content = file.read_text(encoding="utf-8")
    except (FileNotFoundError, IsADirectoryError, OSError):
        console.print(f"[red]✗[/] License file not found: {file}")
        raise typer.Exit(1)
    if len(content) > 20000:
        console.print("[red]✗[/] License file is too large")
        raise typer.Exit(1)
    params = {"content": content}
    if fingerprint is not None:
        params["machine_fingerprint"] = fingerprint
    _run("LICENSE.VERIFY_OFFLINE", params)
