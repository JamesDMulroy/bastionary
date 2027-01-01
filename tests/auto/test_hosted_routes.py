"""Every hosted page has a route, every route has a page, and every hosted script is loaded."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "app"))

import main

HOSTED = ROOT / "app" / "hosted"
STATIC = ROOT / "app" / "static"


def test_pages_and_routes_match():
    routed = {name for _, name in main._UI_PAGES}
    files = {p.name for p in HOSTED.glob("*.html")}
    assert sorted(files - routed) == [], "page files no route serves"
    assert sorted(routed - files) == [], "routes with no page file"


def test_every_hosted_script_and_stylesheet_is_used():
    pages = "".join(p.read_text(encoding="utf-8") for p in HOSTED.glob("*.html"))
    for f in sorted((STATIC / "hosted").iterdir()):
        if f.suffix in (".js", ".css"):
            assert f"/static/hosted/{f.name}" in pages, f"{f.name} is loaded by no page"
