"""Complexity may only go down.

No new function may be more complex than MAX_COMPLEXITY (ruff's McCabe
count), and no new file may be longer than MAX_LINES. The functions and
files already over those limits are listed in complexity_baseline.txt with
their current size; each may shrink but not grow. When one drops under the
limit, delete its line.
"""
import importlib.util
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
BASELINE = Path(__file__).with_name("complexity_baseline.txt")
MAX_COMPLEXITY = 15
MAX_LINES = 300
SOURCES = ("app", "cli")
C901 = re.compile(r"^(.+?):\d+:\d+: C901 `(.+?)` is too complex \((\d+) > \d+\)")


def _baseline() -> tuple[dict[str, int], dict[str, int]]:
    funcs: dict[str, int] = {}
    files: dict[str, int] = {}
    for line in BASELINE.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        kind, key, size = line.split()
        (funcs if kind == "function" else files)[key] = int(size)
    return funcs, files


def _complex_functions() -> dict[str, int]:
    out = subprocess.run(
        [sys.executable, "-m", "ruff", "check", "--isolated", "--select", "C901",
         "--config", f"lint.mccabe.max-complexity={MAX_COMPLEXITY}",
         "--output-format", "concise", *SOURCES],
        cwd=ROOT, capture_output=True, text=True, timeout=300, check=False,
    ).stdout
    found: dict[str, int] = {}
    for line in out.splitlines():
        m = C901.match(line)
        if m:
            key = f"{Path(m.group(1)).as_posix()}::{m.group(2)}"
            found[key] = max(found.get(key, 0), int(m.group(3)))
    return found


def _long_files() -> dict[str, int]:
    found = {}
    for src in SOURCES:
        for f in (ROOT / src).rglob("*.py"):
            rel = f.relative_to(ROOT).as_posix()
            if "/alembic/versions/" in rel:
                continue
            n = len(f.read_text(encoding="utf-8", errors="replace").splitlines())
            if n > MAX_LINES:
                found[rel] = n
    return found


@pytest.mark.skipif(importlib.util.find_spec("ruff") is None, reason="ruff is a dev requirement")
def test_no_function_grows_more_complex():
    allowed, _ = _baseline()
    worse = {k: v for k, v in _complex_functions().items() if v > allowed.get(k, MAX_COMPLEXITY)}
    assert worse == {}, f"over the complexity limit or grown past the baseline: {worse}"


def test_no_file_grows_longer():
    _, allowed = _baseline()
    worse = {k: v for k, v in _long_files().items() if v > allowed.get(k, MAX_LINES)}
    assert worse == {}, f"over {MAX_LINES} lines or grown past the baseline: {worse}"


def test_baseline_lists_only_real_offenders():
    funcs, files = _baseline()
    stale = sorted(set(files) - set(_long_files()))
    if importlib.util.find_spec("ruff") is not None:
        stale += sorted(set(funcs) - set(_complex_functions()))
    assert stale == [], f"now under the limit; delete from complexity_baseline.txt: {stale}"
