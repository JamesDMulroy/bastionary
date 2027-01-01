"""Every destructive command a hosted page sends is behind a confirm step.

A confirm step is a confirm() prompt, a "confirm" checkbox the function checks,
or a two-step function whose name starts with "confirm" (the first click only
shows the warning). Static, so it runs in CI; tests/ui checks it in a browser.
"""

import pathlib
import re

HOSTED = pathlib.Path(__file__).resolve().parents[2] / "app" / "static" / "hosted"
VERBS = ("DELETE|REVOKE|REMOVE|PURGE|DEACTIVATE|DISABLE|ROTATE|WIPE|RESET|ERASE|"
         "TERMINATE|UNLINK|DESTROY")
DESTRUCTIVE = re.compile(
    r"""['"]([A-Z_]+\.(?:[A-Z_]+\.)*(?:""" + VERBS + r""")[A-Z_]*)['"]""")
FUNCTION = re.compile(r"(?:async\s+)?function\s+(\w+)\s*\([^)]*\)\s*\{")
ASKS = re.compile(r"\bconfirm\(|-confirm'\)\.checked|-confirm\"\)\.checked")


def _functions(text):
    starts = [(m.start(), m.group(1)) for m in FUNCTION.finditer(text)]
    for i, (start, name) in enumerate(starts):
        end = starts[i + 1][0] if i + 1 < len(starts) else len(text)
        yield name, text[start:end]


def test_destructive_commands_ask_first():
    unasked = []
    for path in sorted(HOSTED.glob("*.js")):
        for name, body in _functions(path.read_text(encoding="utf-8")):
            codes = DESTRUCTIVE.findall(body)
            if codes and not (ASKS.search(body) or name.startswith("confirm")):
                unasked.append(f"{path.name}:{name}:{codes[0]}")
    assert not unasked, "destructive calls with no confirm step: " + ", ".join(unasked)


def test_the_scan_finds_destructive_calls():
    found = sum(len(DESTRUCTIVE.findall(p.read_text(encoding="utf-8")))
                for p in HOSTED.glob("*.js"))
    assert found > 30
