"""Strict Content-Security-Policy for hosted pages that carry no inline script or style.

A page qualifies when its HTML has no inline <script>, no on*= handler attribute, no
javascript: URL, no <style> block and no style= attribute, and the same holds for every
/static script it loads (markup built in template strings counts, and so do
createElement('style') and setAttribute('style', ...)). Scripts may still set
element.style properties: CSP does not cover the CSSOM. Every page qualifies today, and
middleware/security_headers.py
serves STRICT_CSP for all HTML; tests/auto/test_hosted_csp.py keeps it that way.
"""

import re
from pathlib import Path

STATIC_DIR = Path(__file__).parent / "static"

STRICT_CSP = (
    "default-src 'self'; script-src 'self'; "
    "style-src 'self'; "
    "font-src 'self'; img-src 'self' data:; connect-src 'self'; "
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
_STYLE_TAG = re.compile(r"<style\b", re.IGNORECASE)
_STYLE_ATTR = re.compile(r"""(?:^|[\s"'`/])style\s*=\s*["'\\`]""", re.IGNORECASE)
# In markup an attribute value may be unquoted (style=color:red); script text is held to the
# quoted form, since a bare "style = x" there is an ordinary variable.
_HANDLER_BARE = re.compile(r"""(?:^|[\s"'`/])on""" + _EVENTS + r"""\s*=\s*[^\s>"'`=]""", re.IGNORECASE)
_TAG = re.compile(r"<[a-zA-Z][^>]*>")
_STYLE_ATTR_BARE = re.compile(r"""(?:^|[\s"'`/])style\s*=\s*[^\s>"'`=]""", re.IGNORECASE)
_STYLE_JS = re.compile(r"""(?:createElement|setAttribute)\(\s*["'`]style["'`]""", re.IGNORECASE)
_STATIC_SRC = re.compile(r"""<script\b[^>]*\bsrc=["']/static/([\w./-]+\.js)["']""", re.IGNORECASE)


def problems(html: str) -> list[str]:
    """Every reason this page would need 'unsafe-inline' (script or style), scripts it loads included."""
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
        found += _text_problems(where, text, markup=where == "page")
    return found


def script_problems(path: Path) -> list[str]:
    """The same checks for one script file, whether or not a page loads it yet."""
    return _text_problems(path.name, path.read_text(encoding="utf-8"), markup=False)


def _text_problems(where: str, text: str, markup: bool) -> list[str]:
    found = []
    # Unquoted values only matter inside real tags: escaped sample code (&lt;b onClick={f}&gt;) is text.
    tags = "\n".join(_TAG.findall(text)) if markup else ""
    for rx, src in ((_HANDLER, text), (_HANDLER_BARE, tags)):
        for m in rx.finditer(src):
            found.append(f"{where}: handler {m.group(0).strip()[:24]}")
    if _JS_URL.search(text):
        found.append(f"{where}: javascript: URL")
    if _STYLE_TAG.search(text):
        found.append(f"{where}: <style> block")
    for rx, src in ((_STYLE_ATTR, text), (_STYLE_ATTR_BARE, tags)):
        for m in rx.finditer(src):
            found.append(f"{where}: attribute {m.group(0).strip()[:24]}")
    if _STYLE_JS.search(text):
        found.append(f"{where}: inline style built in script")
    return found


def is_inline_free(page: Path) -> bool:
    return not problems(page.read_text(encoding="utf-8"))
