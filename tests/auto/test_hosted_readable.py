"""Hosted pages stay readable and usable on a phone: no text under 11 px, a phone menu, big enough checkboxes."""
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
STATIC = ROOT / "app" / "static"
CSS = sorted((STATIC / "hosted").glob("*.css")) + [STATIC / "nav.css"]
MARKUP = sorted((ROOT / "app" / "hosted").glob("*.html")) + sorted((STATIC / "hosted").glob("*.js"))
MIN_PX = 11.0


def _px(value: str, unit: str) -> float:
    return float(value) * (16.0 if unit in ("rem", "em") else 1.0)


@pytest.mark.parametrize("path", CSS, ids=lambda p: p.name)
def test_css_sets_no_text_under_11px(path):
    text = path.read_text(encoding="utf-8")
    small = [m.group(0) for m in re.finditer(r"font-size:\s*([0-9.]+)(px|rem|em)\b", text)
             if _px(m.group(1), m.group(2)) < MIN_PX]
    assert small == []


@pytest.mark.parametrize("path", MARKUP, ids=lambda p: p.name)
def test_markup_uses_no_text_class_under_11px(path):
    text = path.read_text(encoding="utf-8")
    small = [m.group(0) for m in re.finditer(r"(?:u-font-size-|text-\[)([0-9.]+)px", text)
             if float(m.group(1)) < MIN_PX]
    assert small == []


def test_phone_menu_is_built_and_shown():
    js = (STATIC / "nav.js").read_text(encoding="utf-8")
    css = (STATIC / "nav.css").read_text(encoding="utf-8")
    assert "nav-menu-toggle" in js and "aria-expanded" in js
    # Descendant, not child: several pages wrap the link row in an extra div.
    assert r"nav.nav-open .hidden.md\:flex" in css


def test_checkboxes_are_at_least_18px():
    css = (STATIC / "hosted" / "utilities.css").read_text(encoding="utf-8")
    assert re.search(r"input\[type=checkbox\], input\[type=radio\] \{ width: 18px; height: 18px;", css)
