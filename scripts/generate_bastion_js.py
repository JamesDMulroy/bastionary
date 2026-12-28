#!/usr/bin/env python3
"""Regenerate the command tables of the browser SDK from the command registry.

Reads every ``registry.register("NAME", ...)`` in ``app/commands/definitions.py``
and rewrites the ``BASTION_COMMANDS`` table in ``sdk/js/bastion.js`` and
``sdk/js/bastion.esm.js`` (plus the flat per-command exports of the ESM build).
Method names that already exist in the SDK are kept, so a regeneration never
renames a call that applications already use.

    python scripts/generate_bastion_js.py           # rewrite the SDK files
    python scripts/generate_bastion_js.py --check   # exit 1 if they are stale
"""
from __future__ import annotations

import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
DEFINITIONS = ROOT / "app" / "commands" / "definitions.py"
SDK_DIR = ROOT / "sdk" / "js"
SDK_FILES = ("bastion.js", "bastion.esm.js")

RESERVED = {
    "delete", "export", "import", "new", "in", "default", "switch", "class", "function", "return", "void",
    "with", "enum", "try", "do", "if", "for", "typeof", "var", "let", "const", "static", "yield", "await",
    "super", "this", "null", "true", "false", "case", "catch", "continue", "debugger", "else", "finally",
    "instanceof", "throw", "while", "break", "extends", "package", "private", "protected", "public",
    "interface", "implements",
}
TABLE_RE = re.compile(r"const BASTION_COMMANDS = Object\.freeze\(\{\n.*?\n\}\);", re.DOTALL)
FLAT_LINE = (
    r"export async function (\w+)\(params, client\) \{ return \(client \|\| _bastionDefaultClient\(\)\)"
    r"\.execute\('([A-Z0-9_.]+)', params \|\| \{\}\); \}"
)
FLAT_BLOCK_RE = re.compile(r"(?:" + FLAT_LINE + r"\n)+")


def command_names() -> list[str]:
    text = DEFINITIONS.read_text(encoding="utf-8")
    return sorted(set(re.findall(r"registry\.register\(\s*[\"']([A-Z0-9_.]+)[\"']", text)))


def camel(name: str) -> str:
    parts = [p for p in re.split(r"[_.]", name.lower()) if p]
    out = parts[0] + "".join(p.capitalize() for p in parts[1:])
    return out + "_" if out in RESERVED else out


def existing_names(source: str) -> dict[str, tuple[str, str]]:
    """Map command code -> (namespace, method) as the SDK file names it today."""
    found: dict[str, tuple[str, str]] = {}
    match = TABLE_RE.search(source)
    if not match:
        return found
    namespace = None
    for line in match.group(0).splitlines():
        m = re.match(r"\s{2}(\w+): Object\.freeze\(\{", line)
        if m:
            namespace = m.group(1)
            continue
        m = re.match(r"\s{4}(\w+): '([A-Z0-9_.]+)',?", line)
        if m and namespace:
            found[m.group(2)] = (namespace, m.group(1))
    return found


def render(source: str, names: list[str], known: dict[str, tuple[str, str]], esm: bool) -> str:
    flat_known = {code: fn for fn, code in re.findall(FLAT_LINE, source)}
    table: dict[str, dict[str, str]] = {}
    for name in names:
        namespace, rest = name.split(".", 1)
        ns, method = known.get(name) or (camel(namespace), camel(rest))
        if method in table.setdefault(ns, {}):
            raise SystemExit(f"name clash in the SDK table: {name} -> {ns}.{method}")
        table[ns][method] = name

    lines = ["const BASTION_COMMANDS = Object.freeze({"]
    flat = []
    for ns in sorted(table):
        lines.append(f"  {ns}: Object.freeze({{")
        for method in sorted(table[ns]):
            code = table[ns][method]
            lines.append(f"    {method}: '{code}',")
            fn = flat_known.get(code) or (ns + method[0].upper() + method[1:])
            flat.append(
                f"export async function {fn}(params, client) "
                f"{{ return (client || _bastionDefaultClient()).execute('{code}', params || {{}}); }}"
            )
        lines.append("  }),")
    lines.append("});")
    block = "\n".join(lines)

    out, count = TABLE_RE.subn(lambda _m: block, source, count=1)
    if count != 1:
        raise SystemExit("BASTION_COMMANDS table not found")
    if esm:
        out, count = FLAT_BLOCK_RE.subn(lambda _m: "\n".join(flat) + "\n", out, count=1)
        if count != 1:
            raise SystemExit("flat export block not found in the ESM build")
    return out


def main(argv: list[str]) -> int:
    check = "--check" in argv
    names = command_names()
    known = existing_names((SDK_DIR / "bastion.js").read_text(encoding="utf-8"))
    stale = []
    for filename in SDK_FILES:
        path = SDK_DIR / filename
        source = path.read_text(encoding="utf-8")
        result = render(source, names, known, esm=filename.endswith(".esm.js"))
        if result != source:
            stale.append(filename)
            if not check:
                path.write_text(result, encoding="utf-8", newline="\n")
    if check and stale:
        print("stale SDK files (run scripts/generate_bastion_js.py):", ", ".join(stale))
        return 1
    print(f"{len(names)} commands; {'checked' if check else 'written'}: {', '.join(SDK_FILES)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
