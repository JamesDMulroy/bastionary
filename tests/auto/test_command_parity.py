"""Every interface reaches the same command set, and the manifest describes it.

One registry (app/commands/definitions.py) is the source of truth. The web
clients, the SDKs and the CLI all reach it through POST /api/v1/execute, and
GET /api/v1/commands serves it as the tool manifest. These tests fail when a
client names a command the server does not have, or when the manifest stops
describing a command well enough for a tool or agent to call it.
"""
import json
import pathlib
import re

import commands.definitions  # noqa: F401 - registers the commands
from commands.registry import registry

ROOT = pathlib.Path(__file__).resolve().parents[2]
SCANNED = ("clients", "sdk", "cli", "app", "scripts")
SUFFIXES = {".py", ".ts", ".tsx", ".js", ".mjs", ".vue", ".svelte", ".html"}
SKIPPED = {"node_modules", "dist", "build", ".next", "__pycache__", "tests", "test"}
CALL = re.compile(r"""\bexecute\(\s*['"]([A-Z][A-Z0-9_]*(?:\.[A-Z0-9_]+)+)['"]""")


def _codes():
    return {c["code"] for c in registry.list_commands()}


def _called_commands():
    found = {}
    for top in SCANNED:
        for path in (ROOT / top).rglob("*"):
            if path.suffix not in SUFFIXES or SKIPPED & set(path.parts):
                continue
            for match in CALL.finditer(path.read_text(encoding="utf-8", errors="ignore")):
                found.setdefault(match.group(1), set()).add(str(path.relative_to(ROOT)))
    return found


def test_every_called_command_is_registered():
    called = _called_commands()
    assert called, "the scan found no execute() calls; the pattern is broken"
    missing = {code: sorted(paths) for code, paths in called.items() if code not in _codes()}
    assert not missing, missing


def test_cli_names_only_registered_commands():
    codes = _codes()
    text = (ROOT / "cli" / "bastionary_cli" / "main.py").read_text(encoding="utf-8")
    named = set(re.findall(r'"([A-Z][A-Z0-9_]*(?:\.[A-Z0-9_]+)+)"', text))
    assert named, "the CLI names no commands; the pattern is broken"
    assert named <= codes, sorted(named - codes)


def test_manifest_describes_every_command():
    manifest = registry.list_commands()
    assert len(manifest) == len(_codes())
    for entry in manifest:
        assert entry["description"], entry["code"]
        assert entry["category"], entry["code"]
        assert isinstance(entry["auth_required"], bool), entry["code"]
        json.dumps(entry)  # a tool manifest must serialise


def test_manifest_route_is_served():
    from routers.execute import router

    paths = {(route.path, method) for route in router.routes for method in getattr(route, "methods", ())}
    assert ("/commands", "GET") in paths
    assert ("/execute", "POST") in paths
