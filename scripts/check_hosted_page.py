"""Check that a hosted page runs under the strict CSP: python scripts/check_hosted_page.py login [more...]

Passes when the page and the /static scripts it loads have no inline script, handler attribute
or javascript: URL, every data-click/submit/input/change name is passed to Actions.register()
in the page script, and the page script still parses (node --check, when node is installed).
"""

import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app"))
import hosted_csp

_ACTION = re.compile(r"""data-(?:click|submit|input|change)=["\\]*([A-Za-z_$][\w$]*)""")
_REGISTER = re.compile(r"Actions\.register\(\s*\{(.*?)\}\s*\)", re.DOTALL)
_KEY = re.compile(r"(?:^|,)\s*([A-Za-z_$][\w$]*)\s*(?=[,:]|$)")
_BARE_FETCH = re.compile(r"(?<![\w.$])fetch\s*\(")
_NET = re.compile(r"\bbx(?:Fetch|Json|Command)\s*\(")
_UNSAFE = re.compile(r"\beval\s*\(|new\s+Function\s*\(|set(?:Timeout|Interval)\s*\(\s*['\"`]")


def check(stem: str) -> list[str]:
    html_path = ROOT / "app" / "hosted" / f"{stem}.html"
    js_path = ROOT / "app" / "static" / "hosted" / f"{stem}.js"
    html = html_path.read_text(encoding="utf-8")
    found = hosted_csp.problems(html)
    js = js_path.read_text(encoding="utf-8") if js_path.is_file() else ""
    registered = set()
    for body in _REGISTER.findall(js):
        registered |= set(_KEY.findall(re.sub(r"//[^\n]*|\s+", " ", body)))
    for name in sorted(set(_ACTION.findall(html + js)) - registered):
        found.append(f"data action '{name}' is not in Actions.register(...)")
    if _ACTION.search(html + js) and '/static/actions.js' not in html:
        found.append("page uses data actions but does not load /static/actions.js")
    if _BARE_FETCH.search(js):
        found.append("page script calls fetch() directly; use bxFetch() from /static/net.js")
    if _NET.search(js):
        net_at = html.find('/static/net.js')
        page_at = html.find(f'/static/hosted/{stem}.js')
        if net_at < 0 or (page_at >= 0 and net_at > page_at):
            found.append("page script uses bxFetch/bxJson/bxCommand but /static/net.js is not loaded before it")
    if _UNSAFE.search(js):
        found.append("eval, new Function or a string timer in the page script")
    node = shutil.which("node")
    if js and node:
        r = subprocess.run([node, "--check", str(js_path)], capture_output=True, text=True, check=False)
        if r.returncode:
            found.append("node --check: " + (r.stderr.strip().splitlines() or ["failed"])[-1])
    return found


def main(stems: list[str]) -> int:
    bad = 0
    for stem in stems:
        found = check(stem)
        bad += bool(found)
        print(f"{stem}: " + ("ok" if not found else f"{len(found)} problem(s)"))
        for p in found[:40]:
            print("  - " + p)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
