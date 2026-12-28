"""Renderer security without ORM initialization; covers: BAS-001.

Executes the actual renderer and its pure helpers from each source AST with
synthetic page objects. This does not substitute for module/HTTP/browser gates.
"""
import ast
import re
import unittest
from html import escape
from html.parser import HTMLParser
from pathlib import Path
from types import SimpleNamespace


class ScriptTags(HTMLParser):
    """Independent HTML-context oracle; covers: BAS-001."""

    def __init__(self):
        # covers: BAS-001
        super().__init__()
        self.scripts = []
        self.form_actions = []

    def handle_starttag(self, tag, attrs):
        # covers: BAS-001
        if tag == "script":
            self.scripts.append(dict(attrs))
        elif tag == "form":
            self.form_actions.append(dict(attrs).get('action'))


def renderer_namespace(relative):
    """Load exact view functions without registering duplicate ORM tables.

    covers: BAS-001
    """
    source = Path(__file__).resolve().parents[2] / relative
    names = {"_hex_decode", "_css_code_point", "_css_units", "_filter_css_units",
             "sanitize_custom_css", "_sanitize_css_token", "render_login_html"}
    functions = [node for node in ast.parse(source.read_text(encoding="utf-8")).body
                 if isinstance(node, ast.FunctionDef) and node.name in names]
    namespace = {"App": SimpleNamespace, "ManagedLoginPage": SimpleNamespace,
                 "escape": escape, "re": re}
    exec(compile(ast.Module(body=functions, type_ignores=[]), str(source), "exec"), namespace)  # noqa: S102 - runs this repo's own source
    return namespace


def render(namespace, css, **changes):
    """Render synthetic input through unchanged view parameters; covers: BAS-001."""
    app = SimpleNamespace(name="Synthetic app", slug="synthetic-app")
    fields = {"title": None, "subtitle": None, "logo_url": None, "font_family": None,
                  "primary_color": None, "secondary_color": None, "background_style": "default",
                  "allowed_identity_providers": [], "custom_css": css}
    fields.update(changes)
    return namespace["render_login_html"](app, SimpleNamespace(**fields))


class ManagedLoginCssContract(unittest.TestCase):
    """Both supported source trees must enforce the same context; covers: BAS-001."""

    sources = ("app/services/managed_login.py",)

    def test_stored_css_cannot_escape_style(self):
        # covers: BAS-001
        payloads = (
            "</style><script>globalThis.__run3CssExecuted=1</script><style>",
            "</StYlE\t><script>globalThis.__run3CssExecuted=2</script><style>",
            r"\3c /style\3e \3c script\3e globalThis.__run3CssExecuted=3\3c /script\3e",
        )
        for source in self.sources:
            namespace = renderer_namespace(source)
            for payload in payloads:
                with self.subTest(source=source, payload=payload):
                    parser = ScriptTags()
                    parser.feed(render(namespace, payload))
                    self.assertEqual(parser.scripts, [])

    def test_nested_import_tokens_reach_fixed_point(self):
        # covers: BAS-001
        # Deliberately exceeds the pre-fix loop's 20 passes; no product workload cap.
        payload = "@import"
        for _ in range(25):
            payload = "@im" + payload + "port"
        for source in self.sources:
            with self.subTest(source=source):
                clean = renderer_namespace(source)["sanitize_custom_css"](payload)
                self.assertNotIn("@import", clean.lower())
                self.assertEqual(clean, "")

    def test_legitimate_css_and_empty_values_remain_supported(self):
        # covers: BAS-001
        css = ".hero { color: teal; }"
        for source in self.sources:
            with self.subTest(source=source):
                namespace = renderer_namespace(source)
                self.assertEqual(namespace["sanitize_custom_css"](css), css)
                self.assertEqual(namespace["sanitize_custom_css"](None), "")
                self.assertIn(css, render(namespace, css))

    def test_theme_values_cannot_create_extra_declarations(self):
        # covers: BAS-001
        payload = "red;} body{background:url(javascript:alert(1));}"
        for source in self.sources:
            with self.subTest(source=source):
                clean = renderer_namespace(source)["_sanitize_css_token"](payload, "teal")
                self.assertFalse(any(char in clean for char in "{};()<>@\\"))
                self.assertNotIn("javascript:", clean.lower())

    def test_css_invalid_code_points_remain_utf8_encodable(self):
        # covers: BAS-001
        for source in self.sources:
            namespace = renderer_namespace(source)
            for css in (r'\D800', r'\0', r'\110000', r'\10FFFF', '\ud800'):
                with self.subTest(source=source, css=css):
                    rendered = render(namespace, css)
                    rendered.encode('utf-8', errors='strict')
                    if css != r'\10FFFF':
                        self.assertIn('\ufffd', rendered)

    def test_functional_colours_fonts_and_child_selectors_are_preserved(self):
        # covers: BAS-001
        css = '.hero > p { color: teal; content: "/*literal*/"; }'
        font = '"Open Sans", sans-serif'
        for source in self.sources:
            with self.subTest(source=source):
                namespace = renderer_namespace(source)
                self.assertEqual(namespace['sanitize_custom_css'](css), css)
                self.assertEqual(namespace['_sanitize_css_token']('rgb(1,2,3)', 'teal'), 'rgb(1,2,3)')
                rendered = render(namespace, css, primary_color='rgb(1,2,3)', font_family=font)
                self.assertIn('--primary: rgb(1,2,3);', rendered)
                self.assertIn('--font: '+font+';', rendered)

    def test_unquoted_url_comment_characters_preserve_later_declarations(self):
        # covers: BAS-001
        for source in self.sources:
            namespace = renderer_namespace(source)
            for function in ('url', 'URL', r'\75rl'):
                css = '.hero { background-image: ' + function + '(https://assets.example/a/*b); color: teal; }'
                with self.subTest(source=source, function=function):
                    clean = namespace['sanitize_custom_css'](css)
                    self.assertIn('); color: teal; }', clean)
                    self.assertNotIn('<', clean)
            self.assertEqual(namespace['sanitize_custom_css']('url("a")/*comment*/ .hero { color: teal; }'),
                             'url("a") .hero { color: teal; }')

    def test_malformed_url_cannot_hide_scalar_declaration_boundaries(self):
        # covers: BAS-001
        for source in self.sources:
            namespace = renderer_namespace(source)
            for function in ('url', 'URL', r'\75rl'):
                payload = function + '(x");}.panel{display:none!important;}")'
                with self.subTest(source=source, function=function):
                    self.assertEqual(namespace['_sanitize_css_token'](payload, 'teal'), 'teal')
                    self.assertNotIn('.panel{display:none!important;}', render(namespace, '', font_family=payload))

    def test_form_action_matches_registered_hosted_post_route(self):
        # covers: BAS-001
        root = Path(__file__).resolve().parents[2] / 'app'
        router = ast.parse((root / 'routers/managed_login.py').read_text(encoding='utf-8'))
        post_paths = [decorator.args[0].value for node in router.body
                      if isinstance(node, ast.AsyncFunctionDef) for decorator in node.decorator_list
                      if isinstance(decorator, ast.Call) and isinstance(decorator.func, ast.Attribute)
                      and decorator.func.attr == 'post']
        self.assertEqual(post_paths, ['/app/{slug}/login'])
        main = ast.parse((root / 'main.py').read_text(encoding='utf-8'))
        mounts = [node for node in ast.walk(main) if isinstance(node, ast.Call)
                  and isinstance(node.func, ast.Attribute) and node.func.attr == 'include_router'
                  and node.args and isinstance(node.args[0], ast.Attribute)
                  and isinstance(node.args[0].value, ast.Name) and node.args[0].value.id == 'managed_login']
        self.assertEqual(len(mounts), 1)
        self.assertFalse(any(keyword.arg == 'prefix' for keyword in mounts[0].keywords))
        for source in self.sources:
            with self.subTest(source=source):
                parser = ScriptTags()
                parser.feed(render(renderer_namespace(source), ''))
                self.assertEqual(parser.form_actions, [post_paths[0].replace('{slug}', 'synthetic-app')])

    def test_comment_escape_and_component_boundaries(self):
        # covers: BAS-001
        for source in self.sources:
            namespace = renderer_namespace(source)
            for payload in ('@im/**/port', r'\40 import', r'javas\63ript:', 'expression \t\n('):
                with self.subTest(source=source, payload=payload):
                    self.assertEqual(namespace['sanitize_custom_css'](payload), '')
            self.assertEqual(namespace['sanitize_custom_css']('body { color: teal; }/*unterminated'),
                             'body { color: teal; }')
            for payload in ('rgb(1,2,3', "'unterminated", '#fff;--attack:red'):
                with self.subTest(source=source, payload=payload):
                    self.assertEqual(namespace['_sanitize_css_token'](payload, 'teal'), 'teal')
            value = 'color-mix(in srgb, rgb(1,2,3), hsl(1 2% 3%))'
            self.assertEqual(namespace['_sanitize_css_token'](value, 'teal'), value)


if __name__ == "__main__":
    unittest.main()
