"""Bastionary CLI entry point."""

from __future__ import annotations

import json
import sys
from typing import Optional

import typer
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt
from rich.table import Table

from bastionary_cli import __version__
from bastionary_cli.client import BastionaryError, Client
from bastionary_cli.config import CliConfig
from bastionary_cli.licensing import offline_app, payment_app, trial_app

app = typer.Typer(
    name="bastionary",
    help="Bastionary CLI — auth, licensing, providers (and more).",
    no_args_is_help=True,
    rich_markup_mode="rich",
)
console = Console()


def _client() -> Client:
    return Client(CliConfig.load())


def _print_result(data) -> None:
    console.print_json(json.dumps(data, default=str))


# ── core ──────────────────────────────────────────────────────────────────────

@app.command()
def version():
    """Show CLI version."""
    console.print(f"[bold cyan]bastionary[/] {__version__}")


@app.command()
def init(
    api_url: Optional[str] = typer.Option(None, "--api-url", help="Bastionary API base URL"),
    skip_login: bool = typer.Option(False, "--skip-login"),
):
    """Interactive onboarding wizard — set API URL, log in, save profile."""
    cfg = CliConfig.load()
    console.print(Panel.fit(
        "[bold cyan]Welcome to Bastionary[/]\n"
        "Let's get you set up. This takes ~30 seconds.",
        border_style="cyan",
    ))

    url = api_url or Prompt.ask("API URL", default=cfg.api_url)
    cfg.api_url = url.rstrip("/")
    cfg.save()

    client = Client(cfg)
    h = client.health()
    if h.get("status") == "ok" or h.get("status") == "healthy":
        console.print(f"[green]✓[/] Connected to [bold]{cfg.api_url}[/]")
    else:
        console.print(f"[yellow]![/] Could not reach {cfg.api_url}: {h}")

    if not skip_login:
        if Prompt.ask("Log in now?", choices=["y", "n"], default="y") == "y":
            login()

    console.print(Panel.fit(
        "[bold green]All set.[/]\n"
        "Try: [cyan]bastionary status[/], [cyan]bastionary providers[/], [cyan]bastionary commands[/]",
        border_style="green",
    ))


@app.command()
def login(
    email: Optional[str] = typer.Option(None, "--email", "-e"),
    password: Optional[str] = typer.Option(None, "--password", "-p"),
):
    """Log in to the configured Bastionary instance."""
    cfg = CliConfig.load()
    email = email or Prompt.ask("Email")
    password = password or Prompt.ask("Password", password=True)
    client = Client(cfg)
    try:
        data = client.login(email, password)
    except BastionaryError as e:
        console.print(f"[red]✗[/] {e}")
        raise typer.Exit(1)
    cfg.access_token = data.get("access_token") or data.get("token")
    cfg.refresh_token = data.get("refresh_token")
    cfg.user_email = email
    cfg.save()
    console.print(f"[green]✓[/] Logged in as [bold]{email}[/]")


@app.command()
def logout():
    """Forget the saved access token."""
    cfg = CliConfig.load()
    cfg.clear_auth()
    console.print("[green]✓[/] Logged out.")


@app.command()
def status():
    """Show server health and current user."""
    cfg = CliConfig.load()
    client = Client(cfg)
    h = client.health()
    table = Table(title="Bastionary status", border_style="cyan")
    table.add_column("key", style="cyan")
    table.add_column("value")
    table.add_row("API URL", cfg.api_url)
    table.add_row("Health", json.dumps(h))
    table.add_row("Logged in as", cfg.user_email or "[dim]not logged in[/]")
    console.print(table)


# ── command runner ────────────────────────────────────────────────────────────

@app.command(name="exec")
def exec_cmd(
    command: str = typer.Argument(..., help="Command name, e.g. EMAIL.LIST_PROVIDERS"),
    params: Optional[str] = typer.Option(None, "--params", "-p", help="JSON params"),
):
    """Execute any Command-Code API command."""
    parsed: dict = {}
    if params:
        try:
            parsed = json.loads(params)
        except Exception as e:
            console.print(f"[red]✗[/] invalid JSON: {e}")
            raise typer.Exit(1)
    try:
        result = _client().execute(command, parsed)
    except BastionaryError as e:
        console.print(f"[red]✗[/] {e}")
        raise typer.Exit(1)
    _print_result(result)


@app.command()
def commands(prefix: Optional[str] = typer.Argument(None, help="Optional prefix filter (e.g. EMAIL.)")):
    """List every command exposed by the server."""
    try:
        result = _client().execute("META.LIST_COMMANDS", {})
    except BastionaryError as e:
        console.print(f"[red]✗[/] {e}")
        raise typer.Exit(1)
    cmds = (result.get("data") or {}).get("commands") or result.get("commands") or []
    if isinstance(cmds, dict):
        names = sorted(cmds.keys())
    else:
        names = sorted(c if isinstance(c, str) else c.get("name", "") for c in cmds)
    if prefix:
        names = [n for n in names if n.startswith(prefix)]
    table = Table(title=f"Commands ({len(names)})", border_style="cyan")
    table.add_column("name", style="green")
    for n in names:
        table.add_row(n)
    console.print(table)


# ── providers ─────────────────────────────────────────────────────────────────

providers_app = typer.Typer(help="Inspect/configure SMS and email providers.")
app.add_typer(providers_app, name="providers")
app.add_typer(trial_app, name="trial")
app.add_typer(payment_app, name="payment")
app.add_typer(offline_app, name="offline")


def _list_providers_table(title: str, items: list[dict]) -> Table:
    t = Table(title=title, border_style="cyan")
    t.add_column("name", style="green")
    t.add_column("display")
    t.add_column("available")
    for p in items:
        ok = "[green]yes[/]" if p.get("available") else "[red]no[/]"
        t.add_row(p.get("name", ""), p.get("display_name", ""), ok)
    return t


def _providers_for(domain: str) -> list[dict]:
    cmd = {
        "sms": "SMS.LIST_PROVIDERS",
        "email": "EMAIL.LIST_PROVIDERS",
    }[domain]
    result = _client().execute(cmd, {})
    data = result.get("data") if isinstance(result, dict) else result
    if isinstance(data, dict) and "providers" in data:
        return data["providers"]
    return result.get("providers", [])  # type: ignore


@providers_app.command("list")
def providers_list():
    """Show SMS and email providers all at once."""
    try:
        for domain, label in [("sms", "SMS"), ("email", "Email")]:
            console.print(_list_providers_table(label, _providers_for(domain)))
    except BastionaryError as e:
        console.print(f"[red]✗[/] {e}")
        raise typer.Exit(1)


@providers_app.command("set-default")
def providers_set_default(
    domain: str = typer.Argument(..., help="sms | email"),
    name: str = typer.Argument(..., help="provider name"),
):
    """Set the default provider for a given domain."""
    cmd = {
        "sms": "SMS.SET_DEFAULT_PROVIDER",
        "email": "EMAIL.SET_DEFAULT_PROVIDER",
    }.get(domain)
    if not cmd:
        console.print("[red]✗[/] domain must be sms | email")
        raise typer.Exit(1)
    try:
        result = _client().execute(cmd, {"provider": name})
    except BastionaryError as e:
        console.print(f"[red]✗[/] {e}")
        raise typer.Exit(1)
    _print_result(result)


# ── helpful one-shots ────────────────────────────────────────────────────────

@app.command()
def whoami():
    """Show current user info from the server."""
    try:
        _print_result(_client().execute("USER.WHOAMI", {}))
    except BastionaryError as e:
        console.print(f"[red]✗[/] {e}")
        raise typer.Exit(1)


def _entry():
    try:
        app()
    except KeyboardInterrupt:
        console.print("\n[yellow]aborted[/]")
        sys.exit(130)


if __name__ == "__main__":
    _entry()
