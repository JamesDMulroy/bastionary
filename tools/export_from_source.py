#!/usr/bin/env python3
"""Refresh the self-hosted export from the canonical Bastionary app tree."""
from __future__ import annotations

import argparse
import fnmatch
import os
from pathlib import Path
import re
import shutil
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from strip_billing import StripError, scan as scan_billing, strip as strip_billing  # noqa: E402


DEFAULT_KEEP = {"README.md", "LICENSE", "CHANGELOG.md", "QUICKSTART-CHECK.md"}
ROOT_FILES = {"README.md", "LICENSE", "docker-compose.yml", "Dockerfile"}
SECRET_PATTERNS = (
    re.compile(r"sk_live_[A-Za-z0-9]+"),
    re.compile(r"rk_live_[A-Za-z0-9]+"),
    re.compile(r"whsec_[A-Za-z0-9]+"),
    re.compile(r"-----BEGIN [^-\r\n]*PRIVATE KEY-----"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"178\.105\.199\.60"),
    re.compile(r"10\.66\.66\.1"),
    re.compile(r"summitflux-prod", re.IGNORECASE),
)


def _read_list(path: Path) -> list[str]:
    if not path.exists():
        return []
    return [line.strip().replace("\\", "/") for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.lstrip().startswith("#")]


def _excluded(rel: str, rules: list[str]) -> bool:
    normalized = rel.replace(os.sep, "/")
    low = normalized.casefold()
    for rule in rules:
        rule_low = rule.casefold()
        if fnmatch.fnmatchcase(low, rule_low):
            return True
        # Components/fragments also match at any depth, including names such as .env.local.
        literal = rule_low.strip("*/")
        if literal and (literal in low or low == literal or low.startswith(literal + "/") or
                        ("/" + literal + "/") in ("/" + low + "/") or
                        low.endswith("/" + literal)):
            return True
    return False


def _managed_source(src: Path) -> dict[str, Path]:
    app = src / "app"
    if not app.is_dir():
        raise ValueError(f"source does not contain app/: {src}")
    files: dict[str, Path] = {}
    for p in app.rglob("*"):
        if p.is_file():
            files[(Path("app") / p.relative_to(app)).as_posix()] = p
    for name in ROOT_FILES:
        p = src / name
        if p.is_file():
            files[name] = p
    docs = src / "docs"
    if docs.is_dir():
        for p in docs.rglob("*"):
            if p.is_file():
                files[(Path("docs") / p.relative_to(docs)).as_posix()] = p
    return files


def _kept_paths(root: Path) -> set[str]:
    entries = _read_list(root / "tools" / "export-keep.txt")
    if not entries:
        entries = sorted(DEFAULT_KEEP | {"docs/" + p.name for p in (root / "docs").glob("*.md")})
    kept = set()
    for entry in entries:
        if entry.endswith("/"):
            prefix = entry.rstrip("/") + "/"
            kept.add(prefix)
        else:
            kept.add(entry)
    return kept


def _is_kept(rel: str, kept: set[str]) -> bool:
    return rel in kept or any(item.endswith("/") and rel.startswith(item) for item in kept)


def scan_secrets(root: Path) -> list[tuple[str, int, str]]:
    findings = []
    for p in root.rglob("*"):
        if not p.is_file() or ".git" in p.parts:
            continue
        try:
            content = p.read_text(encoding="utf-8")
        except (UnicodeError, OSError):
            continue
        for lineno, line in enumerate(content.splitlines(), 1):
            for pattern in SECRET_PATTERNS:
                for match in pattern.finditer(line):
                    findings.append((p.relative_to(root).as_posix(), lineno, match.group(0)))
    return findings


def export(src: Path, dest: Path, apply: bool) -> int:
    rules = _read_list(dest / "tools" / "export-excludes.txt")
    keep = _kept_paths(dest)
    candidates = _managed_source(src)
    selected = {rel: path for rel, path in candidates.items()
                if not _excluded(rel, rules) and not _is_kept(rel, keep)}
    managed_roots = {"app", "docs", *ROOT_FILES}
    current = {}
    for base in managed_roots:
        target = dest / base
        if target.is_file():
            current[base] = target
        elif target.is_dir():
            for p in target.rglob("*"):
                if p.is_file():
                    current[p.relative_to(dest).as_posix()] = p
    added, changed, removed = [], [], []
    for rel, source in selected.items():
        target = dest / rel
        if not target.exists():
            added.append(rel)
        elif target.read_bytes() != source.read_bytes():
            changed.append(rel)
    for rel in current.keys() - selected.keys():
        if not _is_kept(rel, keep):
            removed.append(rel)
    for label, paths in (("Added", added), ("Changed", changed), ("Removed", removed)):
        print(f"{label} ({len(paths)}):")
        for rel in sorted(paths):
            print(f"  {rel}")
    if apply:
        for rel in sorted(removed, key=lambda x: (x.count("/"), x), reverse=True):
            (dest / rel).unlink(missing_ok=True)
        for rel in sorted(selected):
            target = dest / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(selected[rel], target)
        for folder in sorted((dest / "app", dest / "docs"), key=lambda p: len(p.parts), reverse=True):
            if folder.exists():
                for p in sorted(folder.rglob("*"), reverse=True):
                    if p.is_dir():
                        try:
                            p.rmdir()
                        except OSError:
                            pass
        # The canonical tree carries billing code; whole-file copies bring it back.
        try:
            log, problems = strip_billing(dest, src)
        except StripError as exc:
            print(f"Billing strip failed: {exc}", file=sys.stderr)
            return 1
        print(f"Billing strip: {len(log)} change(s).")
        billing_hits = scan_billing(dest)
        if billing_hits or problems:
            print("Billing scan failed:", file=sys.stderr)
            for line in problems + billing_hits:
                print(f"  {line}", file=sys.stderr)
            return 1
        findings = scan_secrets(dest)
        if findings:
            print("Secret scan failed:", file=sys.stderr)
            for rel, line, value in findings:
                print(f"{rel}:{line}: {value[:3]}…[redacted]", file=sys.stderr)
            return 1
        print(f"Applied export: {len(added)} added, {len(changed)} changed, {len(removed)} removed.")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--src", required=True, type=Path, help="Bastionary source tree containing app/")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry-run", action="store_true")
    mode.add_argument("--apply", action="store_true")
    args = parser.parse_args(argv)
    try:
        return export(args.src.resolve(), Path(__file__).resolve().parents[1], args.apply)
    except (OSError, ValueError) as exc:
        print(f"export failed: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
