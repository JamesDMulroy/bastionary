"""Every hosted page is served, and every link it makes points at a real route.

The SCIM card on /enterprise linked to /api/scim/v2, which has no route, and
the SAML settings page fell back to /api/v1/saml/acs, a path that never
existed. Both were dead links a user could click or copy.
"""
import re
from pathlib import Path

import main
from starlette.routing import Match

APP = Path(main.__file__).resolve().parent
HOSTED = APP / "hosted"
LINK = re.compile(r"""(?:href|action)\s*=\s*["'](/[^"'#?]*)|["'`](/api/[^"'`#?]*)""")
SKIP = ("/static/", "/fonts/")


def _resolves(path: str) -> bool:
    for method in ("GET", "POST"):
        scope = {"type": "http", "path": path, "method": method, "root_path": ""}
        for route in main.app.routes:
            match, _ = route.matches(scope)
            if match is Match.FULL:
                return True
    return False


def _links():
    files = sorted(HOSTED.glob("*.html")) + sorted((APP / "static").rglob("*.js"))
    for f in files:
        text = f.read_text(encoding="utf-8", errors="replace")
        for m in LINK.finditer(text):
            path = m.group(1) or m.group(2)
            if not path or path.startswith(SKIP) or "{" in path or "$" in path:
                continue
            yield f.relative_to(APP).as_posix(), path.rstrip("/") or "/"


def test_every_hosted_page_is_mapped_and_exists():
    mapped = {name for _, name in main._UI_PAGES}
    on_disk = {p.name for p in HOSTED.glob("*.html")}
    assert on_disk - mapped == set(), "hosted pages nobody serves"
    assert mapped - on_disk == set(), "routes that serve a missing file"


def test_hosted_links_resolve_to_routes():
    dead = sorted({(f, p) for f, p in _links() if not _resolves(p)})
    assert dead == [], dead
