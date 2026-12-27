"""The FGA admin page wires the model editor and decision log to real elements."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PAGE = (ROOT / "app" / "hosted" / "fga.html").read_text(encoding="utf-8")
SCRIPTS = {
    name: (ROOT / "app" / "static" / "hosted" / name).read_text(encoding="utf-8")
    for name in ("fga-model.js", "fga-decisions.js")
}


def test_page_loads_both_scripts_after_the_escaper():
    order = [PAGE.index(f'src="/static/{s}"') for s in
             ("esc.js", "hosted/fga.js", "hosted/fga-model.js", "hosted/fga-decisions.js")]
    assert order == sorted(order)


def test_every_element_a_script_looks_up_exists():
    ids = set(re.findall(r'id="([^"]+)"', PAGE))
    for name, js in SCRIPTS.items():
        wanted = set(re.findall(r"(?:\$|byId)\('([a-z]-[\w-]+)'\)", js))
        assert wanted, name
        assert wanted <= ids, (name, wanted - ids)


def test_scripts_escape_server_values_and_use_no_inline_handlers():
    for name, js in SCRIPTS.items():
        assert "escH(" in js, name
        assert not re.search(r"\son[a-z]+\s*=", js), name
        assert "eval(" not in js and "javascript:" not in js, name


def test_decision_log_follows_the_current_namespace():
    js = SCRIPTS["fga-decisions.js"]
    assert "FgaApi.ns()" in js and "var NS" not in js
