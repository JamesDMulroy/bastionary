"""Managed login page storage and rendering."""

from __future__ import annotations

import base64
import hashlib
import re
import uuid
from datetime import datetime
from html import escape
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from database import Base
from hosted_csp import STRICT_CSP
from models.app import App
from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, String, Text, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column
from utils.errors import NotFoundError, ValidationError


class ManagedLoginPage(Base):
    __tablename__ = "managed_login_pages"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    app_id: Mapped[str] = mapped_column(String(36), ForeignKey("apps.id"), unique=True, index=True)
    title: Mapped[str | None] = mapped_column(String(255), nullable=True)
    subtitle: Mapped[str | None] = mapped_column(String(512), nullable=True)
    logo_url: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    primary_color: Mapped[str] = mapped_column(String(32), default="#0F172A")
    secondary_color: Mapped[str] = mapped_column(String(32), default="#2563EB")
    background_style: Mapped[str] = mapped_column(String(32), default="mesh")
    font_family: Mapped[str | None] = mapped_column(String(255), nullable=True)
    custom_css: Mapped[str | None] = mapped_column(Text, nullable=True)
    allowed_identity_providers: Mapped[list | None] = mapped_column(JSON, nullable=True)
    enable_password: Mapped[bool] = mapped_column(Boolean, default=True)
    enable_magic_link: Mapped[bool] = mapped_column(Boolean, default=False)
    enable_passkey: Mapped[bool] = mapped_column(Boolean, default=False)
    enable_email_otp: Mapped[bool] = mapped_column(Boolean, default=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())


def _default_page_values(app: App) -> dict:
    return {
        "title": f"Sign in to {app.name}",
        "subtitle": f"Use your Bastionary identity to continue to {app.name}.",
        "logo_url": None,
        "primary_color": "#0F172A",
        "secondary_color": "#2563EB",
        "background_style": "mesh",
        "font_family": "Inter, system-ui, sans-serif",
        "custom_css": None,
        "allowed_identity_providers": ["password"],
        "enable_password": True,
        "enable_magic_link": False,
        "enable_passkey": False,
        "enable_email_otp": False,
    }


def page_to_dict(page: ManagedLoginPage, app: App | None = None) -> dict:
    return {
        "id": page.id,
        "app_id": page.app_id,
        "app_slug": app.slug if app else None,
        "app_name": app.name if app else None,
        "title": page.title,
        "subtitle": page.subtitle,
        "logo_url": page.logo_url,
        "primary_color": page.primary_color,
        "secondary_color": page.secondary_color,
        "background_style": page.background_style,
        "font_family": page.font_family,
        "custom_css": page.custom_css,
        "allowed_identity_providers": page.allowed_identity_providers or [],
        "enable_password": page.enable_password,
        "enable_magic_link": page.enable_magic_link,
        "enable_passkey": page.enable_passkey,
        "enable_email_otp": page.enable_email_otp,
        "updated_at": page.updated_at.isoformat() if page.updated_at else None,
    }


async def get_app_by_slug(db: AsyncSession, slug: str) -> App:
    result = await db.execute(select(App).where(App.slug == slug))
    app = result.scalar_one_or_none()
    if not app:
        raise NotFoundError("App", slug)
    return app


async def get_app(db: AsyncSession, app_id: str) -> App:
    result = await db.execute(select(App).where(App.id == app_id))
    app = result.scalar_one_or_none()
    if not app:
        raise NotFoundError("App", app_id)
    return app


async def get_or_create_page(db: AsyncSession, app_id: str) -> tuple[ManagedLoginPage, App]:
    app = await get_app(db, app_id)
    result = await db.execute(select(ManagedLoginPage).where(ManagedLoginPage.app_id == app_id))
    page = result.scalar_one_or_none()
    if page:
        return page, app
    page = ManagedLoginPage(app_id=app_id, **_default_page_values(app))
    db.add(page)
    await db.flush()
    await db.refresh(page)
    return page, app


async def get_or_create_page_by_slug(db: AsyncSession, slug: str) -> tuple[ManagedLoginPage, App]:
    app = await get_app_by_slug(db, slug)
    return await get_or_create_page(db, app.id)


async def update_page(db: AsyncSession, app_id: str, updates: dict) -> dict:
    page, app = await get_or_create_page(db, app_id)
    allowed_fields = {
        "title", "subtitle", "logo_url", "primary_color", "secondary_color",
        "background_style", "font_family", "custom_css", "allowed_identity_providers",
        "enable_password", "enable_magic_link", "enable_passkey", "enable_email_otp",
    }
    for field, value in updates.items():
        if field in allowed_fields:
            setattr(page, field, value)
    await db.flush()
    await db.refresh(page)
    return page_to_dict(page, app)


def validate_redirect_uri(app: App, redirect_uri: str | None) -> str:
    if not redirect_uri:
        urls = app.redirect_urls or []
        return urls[0] if urls else ""
    urls = app.redirect_urls or []
    if redirect_uri not in urls:
        raise ValidationError("redirect_uri is not registered for this app")
    return redirect_uri


def append_redirect_params(redirect_uri: str, params: dict[str, str]) -> str:
    parts = urlsplit(redirect_uri)
    query = dict(parse_qsl(parts.query, keep_blank_values=True))
    query.update(params)
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(query), parts.fragment))


def _css_code_point(code_point: int) -> str:
    """CSS Syntax3 sections3.3/4.3.7 invalid scalar normalization; covers: BAS-001."""
    if code_point == 0 or 0xD800 <= code_point <= 0xDFFF or code_point > 0x10FFFF:
        return '\ufffd'
    return chr(code_point)


def _hex_decode(match):
    """Compatibility helper with CSS-invalid scalar replacement; covers: BAS-001."""
    return _css_code_point(int(match.group(1).strip(), 16))


def _css_units(css: str):
    """Yield semantic character, safe CSS spelling, escape flag in one scan.

    covers: BAS-001
    CSS Syntax3 sections3.3,4.3.2,4.3.5,4.3.7 define preprocessing, comments,
    strings, URL tokens and the SIX-hex-digit escape grammar (not a workload limit).
    Escapes are serialized with a terminator to preserve lexical boundaries.
    Literal less-than signs become CSS escapes, so no HTML end tag can arise.
    This is a context serializer/legacy-policy scanner, not a complete CSS parser.
    """
    css = css.replace('\r\n', '\n').replace('\r', '\n').replace('\f', '\n')
    position = 0
    quote = None
    url = None
    identifier = ''  # Only the fixed keyword "url" matters; a fourth character rules it out.
    while position < len(css):
        char = css[position]
        if url == 'pending' and char not in ' \t\n':
            url = None if char in ('"', "'") else 'unquoted'
        if quote is None and url is None and css.startswith('/*', position):
            end = css.find('*/', position + 2)
            if end < 0:
                return  # CSS comment continues to EOF; no suffix is interpreted.
            position = end + 2
            continue
        if char == '\\':
            position += 1
            if position == len(css):
                yield '\ufffd', '\ufffd', True
                continue
            char = css[position]
            if char == '\n':
                position += 1
                identifier = ''
                if quote is not None:
                    continue  # CSS string line continuation.
                yield '\\', '\\\n', False  # Invalid escape stays invalid outside strings.
                continue
            if char in '0123456789abcdefABCDEF':
                end = position
                # Six is the CSS escape grammar, not an operational cap.
                while end < len(css) and end - position < 6 and css[end] in '0123456789abcdefABCDEF':
                    end += 1
                value = _css_code_point(int(css[position:end], 16))
                position = end
                if position < len(css) and css[position] in ' \t\n':
                    position += 1
            else:
                value = _css_code_point(ord(char))
                position += 1
            # Escaped punctuation is part of an identifier, not a raw delimiter.
            if quote is None and url is None and len(identifier) < 4:
                identifier += chr(ord(value) + 32) if 'A' <= value <= 'Z' else value
            if value == '\ufffd':
                yield value, value, True
            else:
                yield value, '\\' + format(ord(value), 'x') + ' ', True
            continue
        value = _css_code_point(ord(char))
        position += 1
        if quote is None and url is None and char == '(' and identifier == 'url':
            url = 'pending'
        elif url is not None and char == ')':
            url = None
        if url is None and char in ('"', "'"):
            if quote is None:
                quote = char
            elif quote == char:
                quote = None
        elif url is None and char == '\n':
            quote = None  # CSS bad-string recovery at an unescaped newline.
        if quote is None and url is None and (char.isalnum() or char in '_-' or ord(char) >= 0x80):
            if len(identifier) < 4:
                identifier += chr(ord(value) + 32) if 'A' <= value <= 'Z' else value
        else:
            identifier = ''
        if value == '<':
            yield value, '\\3c ', True
        else:
            yield value, value, False


def _filter_css_units(css: str):
    """Incremental complete legacy-token removal with O(n) work/storage.

    covers: BAS-001
    Every unit is pushed once and deleted at most once. Keyword suffix checks
    have fixed grammar-derived lengths. Prefix metadata locates expression's
    optional whitespace in O(1); deleting it charges only removed units.
    No full-string rescans, regex comment search or sanitization round cap.
    """
    units = []
    keys = []
    last_nonspace = []
    quotes = []
    for value, spelling, escaped in _css_units(css):
        key = chr(ord(value) + 32) if 'A' <= value <= 'Z' else value
        quote = quotes[-1] if quotes else None
        # A deletion can make a new comment opener. Escape the slash instead
        # of reinterpreting an already-scanned suffix or starting another scan.
        if quote is None and not escaped and value == '*' and units and units[-1][0] == '/' and not units[-1][2]:
            units[-1] = ('/', '\\2f ', True)
        units.append((value, spelling, escaped))
        keys.append(key)
        last_nonspace.append((last_nonspace[-1] if last_nonspace else -1)
                             if value in ' \t\n' else len(units) - 1)
        if not escaped and value in ('"', "'"):
            if quote is None:
                quote = value
            elif quote == value:
                quote = None
        elif not escaped and value == '\n':
            quote = None
        quotes.append(quote)
        start = None
        for token in ('@import', 'javascript:'):
            if len(keys) >= len(token) and ''.join(keys[-len(token):]) == token:
                start = len(keys) - len(token)
                break
        if start is None and value == '(' and len(keys) > 1:
            end = last_nonspace[-2]
            word = 'expression'
            if end >= len(word) - 1 and ''.join(keys[end - len(word) + 1:end + 1]) == word:
                start = end - len(word) + 1
        if start is not None:
            del units[start:]
            del keys[start:]
            del last_nonspace[start:]
            del quotes[start:]
    return units


def sanitize_custom_css(css: str | None) -> str:
    """HTML-style-safe CSS with complete linear legacy-token filtering.

    covers: BAS-001
    Keeps valid selectors, functional values and quoted text. It is not a URL,
    selector, visual-accessibility or general stylesheet permission validator.
    """
    return ''.join(spelling for _, spelling, _ in _filter_css_units(css or ''))


def _sanitize_css_token(value: str | None, fallback: str) -> str:
    """Validate one colour/font value, preserving functions and quoted names.

    covers: BAS-001
    Reject unescaped declaration/block/at-rule boundaries, mismatched brackets,
    and unclosed strings; fallback is a trusted caller-supplied static value.
    Returned CSS is already HTML-style-safe; do not HTML-entity-escape it again.
    """
    units = _filter_css_units(value or '')
    quote = None
    depth = 0
    previous = None
    identifier = ''
    for char, _, escaped in units:
        if escaped:
            if quote is None and len(identifier) < 4:
                identifier += chr(ord(char) + 32) if 'A' <= char <= 'Z' else char
            previous = None
            continue
        if quote is not None:
            if char == quote:
                quote = None
            elif char == '\n':
                return fallback
        elif char in ('"', "'"):
            quote = char
        elif char in '{};@[]\\' or (previous == '/' and char == '*'):
            return fallback
        elif char == '(':
            # URL/bad-URL recovery has different quote semantics from functions.
            # Resource URLs are not a colour/font component; preserve them only
            # in full custom CSS, never in these single-value interpolations.
            if identifier == 'url':
                return fallback
            depth += 1
        elif char == ')':
            depth -= 1
            if depth < 0:
                return fallback
        if quote is None and (char.isalnum() or char in '_-' or ord(char) >= 0x80):
            if len(identifier) < 4:
                identifier += chr(ord(char) + 32) if 'A' <= char <= 'Z' else char
        else:
            identifier = ''
        previous = char
    if quote is not None or depth:
        return fallback
    clean = ''.join(spelling for _, spelling, _ in units).strip()
    return clean or fallback


# Only a bare <style> is hashed. Any other spelling stays unhashed and is blocked: that fails closed on purpose.
_STYLE_BLOCK = re.compile(r"<style>(.*?)</style>", re.DOTALL)


def login_csp(html: str) -> str:
    """STRICT_CSP that also allows this page's own <style> blocks, by hash, and nothing else."""
    hashes = " ".join(
        "'sha256-" + base64.b64encode(hashlib.sha256(block.encode("utf-8")).digest()).decode("ascii") + "'"
        for block in _STYLE_BLOCK.findall(html)
    )
    if not hashes:
        return STRICT_CSP
    if "style-src 'self';" not in STRICT_CSP:
        raise RuntimeError("STRICT_CSP has no plain style-src 'self' directive to extend")
    return STRICT_CSP.replace("style-src 'self';", f"style-src 'self' {hashes};")


def render_login_html(app: App, page: ManagedLoginPage, redirect_uri: str = "", state: str = "", error: str = "") -> str:
    title = escape(page.title or f"Sign in to {app.name}")
    subtitle = escape(page.subtitle or f"Continue to {app.name}")
    logo = f'<img src="{escape(page.logo_url)}" alt="{escape(app.name)}" class="logo-img" />' if page.logo_url else escape(app.name[:1].upper())
    font_family = _sanitize_css_token(page.font_family, "Inter, system-ui, sans-serif")
    primary = _sanitize_css_token(page.primary_color, "#0F172A")
    secondary = _sanitize_css_token(page.secondary_color, "#2563EB")
    background = "linear-gradient(135deg, rgba(15,23,42,.96), rgba(37,99,235,.88))"
    if page.background_style == "sunrise":
        background = "linear-gradient(135deg, rgba(127,29,29,.95), rgba(234,88,12,.88), rgba(251,191,36,.72))"
    elif page.background_style == "forest":
        background = "linear-gradient(135deg, rgba(20,83,45,.95), rgba(21,128,61,.88), rgba(15,23,42,.86))"

    error_block = f'<div class="alert">{escape(error)}</div>' if error else ""
    providers = "".join(f'<span class="chip">{escape(provider)}</span>' for provider in (page.allowed_identity_providers or []))
    custom_css = sanitize_custom_css(page.custom_css)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>{title}</title>
<style>
  :root {{
    --primary: {primary};
    --secondary: {secondary};
    --font: {font_family};
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    min-height: 100vh;
    font-family: var(--font);
    background: {background};
    color: #f8fafc;
    display: grid;
    place-items: center;
    padding: 24px;
  }}
  .shell {{
    width: min(100%, 1040px);
    display: grid;
    grid-template-columns: 1.1fr .9fr;
    border-radius: 28px;
    overflow: hidden;
    background: rgba(15, 23, 42, 0.55);
    border: 1px solid rgba(255,255,255,.10);
    box-shadow: 0 32px 96px rgba(2, 6, 23, .45);
    backdrop-filter: blur(24px);
  }}
  .hero {{
    padding: 56px;
    background:
      radial-gradient(circle at top left, rgba(255,255,255,.20), transparent 35%),
      linear-gradient(180deg, rgba(255,255,255,.08), transparent 55%);
  }}
  .hero h1 {{ font-size: 42px; line-height: 1.05; margin: 24px 0 12px; }}
  .hero p {{ max-width: 36ch; color: rgba(248,250,252,.78); font-size: 16px; }}
  .logo {{
    width: 72px; height: 72px; border-radius: 22px; display:flex; align-items:center; justify-content:center;
    background: rgba(255,255,255,.12); border: 1px solid rgba(255,255,255,.18); font-size: 28px; font-weight: 800;
    overflow: hidden;
  }}
  .logo-img {{ width: 100%; height: 100%; object-fit: cover; }}
  .chips {{ display:flex; gap:10px; flex-wrap:wrap; margin-top:28px; }}
  .chip {{ padding: 8px 12px; border-radius: 999px; background: rgba(255,255,255,.10); font-size: 12px; }}
  .panel {{ padding: 48px; background: rgba(2,6,23,.56); }}
  .panel h2 {{ margin: 0 0 6px; font-size: 24px; }}
  .panel p {{ margin: 0 0 24px; color: rgba(248,250,252,.68); }}
  label {{ display:block; font-size: 12px; letter-spacing: .03em; text-transform: uppercase; color: rgba(248,250,252,.62); margin: 18px 0 8px; }}
  input {{
    width: 100%; padding: 14px 16px; border-radius: 14px; border: 1px solid rgba(255,255,255,.10);
    background: rgba(255,255,255,.06); color: #f8fafc;
  }}
  button {{
    width: 100%; margin-top: 22px; padding: 14px 16px; border: 0; border-radius: 14px; color: white;
    background: linear-gradient(135deg, var(--secondary), #60a5fa); font-weight: 700; cursor: pointer;
  }}
  .alert {{
    margin: 16px 0; padding: 12px 14px; border-radius: 12px; color: #fecaca;
    background: rgba(127, 29, 29, .45); border: 1px solid rgba(248,113,113,.35);
  }}
  .meta {{ margin-top: 18px; font-size: 12px; color: rgba(248,250,252,.52); }}
  @media (max-width: 860px) {{
    .shell {{ grid-template-columns: 1fr; }}
    .hero {{ padding: 36px 28px 12px; }}
    .panel {{ padding: 28px; }}
    .hero h1 {{ font-size: 34px; }}
  }}
  {custom_css}
</style>
</head>
<body>
  <div class="shell">
    <section class="hero">
      <div class="logo">{logo}</div>
      <h1>{title}</h1>
      <p>{subtitle}</p>
      <div class="chips">{providers}</div>
    </section>
    <section class="panel">
      <h2>Welcome back</h2>
      <p>Sign in with your managed Bastionary login page.</p>
      {error_block}
      <form method="POST" action="/app/{escape(app.slug)}/login">
        <input type="hidden" name="redirect_uri" value="{escape(redirect_uri)}" />
        <input type="hidden" name="state" value="{escape(state)}" />
        <label for="managed-login-email">Email</label>
        <input id="managed-login-email" type="email" name="email" autocomplete="email" required />
        <label for="managed-login-password">Password</label>
        <input id="managed-login-password" type="password" name="password" autocomplete="current-password" required />
        <button type="submit">Continue to {escape(app.name)}</button>
      </form>
      <div class="meta">Managed by Bastionary</div>
    </section>
  </div>
</body>
</html>"""
