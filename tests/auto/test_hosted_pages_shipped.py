"""Every UI route has its page in the repository, and no page sells anything."""
import ast
from pathlib import Path
import re
import unittest

APP = Path(__file__).resolve().parents[2] / "app"
HOSTED = APP / "hosted"
PAYMENT_WORDS = re.compile(
    r"stripe|paddle|checkout|billing|dunning|affiliate|payment|invoice|refund|paywall",
    re.IGNORECASE,
)


def _ui_pages():
    tree = ast.parse((APP / "main.py").read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.AnnAssign) and getattr(node.target, "id", "") == "_UI_PAGES":
            return ast.literal_eval(node.value)
    raise AssertionError("_UI_PAGES not found in app/main.py")


class HostedPagesShipped(unittest.TestCase):
    def test_every_route_has_its_page(self):
        names = {name for _route, name in _ui_pages()} | {"landing.html"}
        missing = sorted(n for n in names if not (HOSTED / n).is_file())
        self.assertEqual(missing, [])

    def test_no_page_without_a_route(self):
        names = {name for _route, name in _ui_pages()} | {"landing.html"}
        extra = sorted(p.name for p in HOSTED.glob("*.html") if p.name not in names)
        self.assertEqual(extra, [])

    def test_pages_carry_no_payment_wording(self):
        hits = []
        for page in sorted(HOSTED.glob("*.html")) + sorted((APP / "static" / "hosted").glob("*.js")):
            text = page.read_text(encoding="utf-8")
            if PAYMENT_WORDS.search(text):
                hits.append(page.name)
        self.assertEqual(hits, [])

    def test_no_page_points_at_a_hosted_service(self):
        """Bastionary is download-only: examples point at your own server."""
        root = APP.parent
        files = sorted(HOSTED.glob("*.html")) + sorted((root / "docs").rglob("*.md")) + [root / "README.md"]
        hits = [str(f.relative_to(root)) for f in files if "app.bastionary.com" in f.read_text(encoding="utf-8")]
        self.assertEqual(hits, [])

if __name__ == "__main__":
    unittest.main()
