"""Every label on a hosted page names its control, so screen readers announce each field."""
from html.parser import HTMLParser
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
PAGES = sorted((ROOT / "app" / "hosted").glob("*.html"))
CONTROLS = {"input", "select", "textarea"}


class _Labels(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.open = []  # one entry per open <label>: [has_for, wraps_control, line]
        self.bad = []
        self.fors = []
        self.named_by = set()  # ids referenced by aria-labelledby: a label naming a group

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get("id"):
            self.ids.add(a["id"])
        self.named_by.update((a.get("aria-labelledby") or "").split())
        if tag == "label":
            if a.get("for"):
                self.fors.append((a["for"], self.getpos()[0]))
            self.open.append([bool(a.get("for")), False, self.getpos()[0], a.get("id")])
        elif tag in CONTROLS and self.open:
            self.open[-1][1] = True

    def handle_endtag(self, tag):
        if tag == "label" and self.open:
            has_for, wraps, line, lid = self.open.pop()
            if not has_for and not wraps:
                self.bad.append((line, lid))


def test_pages_found():
    assert len(PAGES) >= 50


@pytest.mark.parametrize("page", PAGES, ids=lambda p: p.stem)
def test_every_label_names_a_control(page):
    p = _Labels()
    p.feed(page.read_text(encoding="utf-8"))
    bad = [f"line {n}: label has no for=, wraps no control and names no group"
           for n, lid in p.bad if lid not in p.named_by]
    bad += [f"line {n}: for={t!r} matches no id" for t, n in p.fors if t not in p.ids]
    assert bad == []
