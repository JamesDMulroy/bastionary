"""Strict Content-Security-Policy for hosted pages that carry no inline script.

A page qualifies when its HTML has no inline <script>, no on*= handler attribute and no
javascript: URL, and the same holds for every /static script it loads (handlers built in
template strings count). Qualifying pages are served with STRICT_CSP; the rest keep the
relaxed policy in middleware/security_headers.py until they are converted.
"""

import re
from pathlib import Path

STATIC_DIR = Path(__file__).parent / "static"

STRICT_CSP = (
    "default-src 'self'; script-src 'self'; "
    "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
    "font-src 'self' https://fonts.gstatic.com; img-src 'self' data:; connect-src 'self'; "
    "object-src 'none'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'"
)

_SCRIPT_TAG = re.compile(r"<script\b([^>]*)>", re.IGNORECASE)
_EVENTS = (
    r"(?:click|dblclick|submit|reset|input|change|select|load|error|abort|focus\w*|blur|"
    r"key\w+|mouse\w+|pointer\w+|touch\w+|drag\w*|drop|scroll|resize|wheel|contextmenu|"
    r"toggle|animation\w+|transition\w+|beforeunload|unload|hashchange|popstate|paste|copy|cut)"
)
_HANDLER = re.compile(r"""(?:^|[\s"'`/])on""" + _EVENTS + r"""\s*=\s*["'\\`]""", re.IGNORECASE)
_JS_URL = re.compile(r"javascript:", re.IGNORECASE)
_STATIC_SRC = re.compile(r"""<script\b[^>]*\bsrc=["']/static/([\w./-]+\.js)["']""", re.IGNORECASE)


def problems(html: str) -> list[str]:
    """Every reason this page needs 'unsafe-inline', including the scripts it loads."""
    found = []
    for attrs in _SCRIPT_TAG.findall(html):
        if not re.search(r"\bsrc\s*=", attrs, re.IGNORECASE):
            found.append("inline <script>")
    sources = {"page": html}
    for rel in _STATIC_SRC.findall(html):
        path = (STATIC_DIR / rel).resolve()
        if STATIC_DIR.resolve() not in path.parents or not path.is_file():
            found.append(f"missing script /static/{rel}")
            continue
        sources[f"/static/{rel}"] = path.read_text(encoding="utf-8")
    for where, text in sources.items():
        for m in _HANDLER.finditer(text):
            found.append(f"{where}: handler {m.group(0).strip()[:24]}")
        if _JS_URL.search(text):
            found.append(f"{where}: javascript: URL")
    return found


def is_inline_free(page: Path) -> bool:
    return not problems(page.read_text(encoding="utf-8"))
