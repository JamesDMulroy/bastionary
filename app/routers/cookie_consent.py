"""Cookie consent integration — per-tenant CMP record + banner script.

Implements [PLANNED] Cookie consent integration feature.

Stores per-tenant cookie-consent policy (banner text, categories, version)
in a small in-memory registry (swap for DB-backed table later) and serves a
self-contained `script.js` snippet that pages can drop in to render the
banner without any third-party CMP dependency.
"""

from __future__ import annotations

import json
import time
from typing import Any

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from pydantic import BaseModel

from middleware.auth import require_user, require_superadmin
from models.user import User
from utils.errors import success_response

router = APIRouter(prefix="/consent/cookies", tags=["consent", "cookies", "cmp"])


# tenant_id -> {policy, updated_at, version}
_policies: dict[str, dict[str, Any]] = {}

# (tenant_id, user_id) -> {choices, recorded_at, version}
_records: dict[tuple[str, str], dict[str, Any]] = {}

DEFAULT_TENANT = "default"

DEFAULT_POLICY: dict[str, Any] = {
    "version": 1,
    "banner_text": (
        "We use cookies to keep you signed in, secure your session, and "
        "measure usage. Choose which categories to allow."
    ),
    "categories": [
        {"key": "necessary", "name": "Strictly necessary", "required": True},
        {"key": "preferences", "name": "Preferences", "required": False},
        {"key": "analytics", "name": "Analytics", "required": False},
        {"key": "marketing", "name": "Marketing", "required": False},
    ],
    "policy_url": "/privacy",
}


def _get_policy(tenant_id: str) -> dict[str, Any]:
    return _policies.get(tenant_id) or _policies.get(DEFAULT_TENANT) or DEFAULT_POLICY


class CookiePolicy(BaseModel):
    banner_text: str | None = None
    categories: list[dict[str, Any]] | None = None
    policy_url: str | None = None
    version: int | None = None


class CookieChoice(BaseModel):
    tenant_id: str = DEFAULT_TENANT
    choices: dict[str, bool]
    version: int | None = None


@router.get("/policy")
async def get_cookie_policy(
    tenant_id: str = Query(DEFAULT_TENANT),
):
    """Public: fetch the cookie-consent policy for a tenant."""
    return success_response(
        "CONSENT.COOKIES.POLICY", {"tenant_id": tenant_id, "policy": _get_policy(tenant_id)}
    )


@router.put("/policy")
async def set_cookie_policy(
    body: CookiePolicy,
    tenant_id: str = Query(DEFAULT_TENANT),
    _admin: User = Depends(require_superadmin),
):
    """Admin: upsert the per-tenant cookie-consent policy."""
    existing = _policies.get(tenant_id, dict(DEFAULT_POLICY))
    patch = {k: v for k, v in body.model_dump().items() if v is not None}
    existing.update(patch)
    if "version" not in patch:
        existing["version"] = int(existing.get("version", 1)) + 1
    existing["updated_at"] = time.time()
    _policies[tenant_id] = existing
    return success_response(
        "CONSENT.COOKIES.POLICY.SET", {"tenant_id": tenant_id, "policy": existing}
    )


@router.post("")
async def record_cookie_choice(
    body: CookieChoice,
    user: User = Depends(require_user),
):
    """User records their cookie choices."""
    policy = _get_policy(body.tenant_id)
    version = body.version if body.version is not None else int(policy.get("version", 1))
    rec = {
        "user_id": user.id,
        "tenant_id": body.tenant_id,
        "choices": body.choices,
        "version": version,
        "recorded_at": time.time(),
    }
    _records[(body.tenant_id, user.id)] = rec
    return success_response("CONSENT.COOKIES.RECORD", rec)


@router.get("")
async def get_my_cookie_choice(
    tenant_id: str = Query(DEFAULT_TENANT),
    user: User = Depends(require_user),
):
    rec = _records.get((tenant_id, user.id))
    return success_response(
        "CONSENT.COOKIES.GET",
        {"tenant_id": tenant_id, "record": rec, "policy": _get_policy(tenant_id)},
    )


@router.get("/script.js")
async def cookie_banner_script(
    tenant_id: str = Query(DEFAULT_TENANT),
):
    """Return a self-contained JS snippet that renders the cookie banner.

    Pages embed it via:
        <script src="/api/consent/cookies/script.js?tenant_id=acme" defer></script>
    """
    policy = _get_policy(tenant_id)
    js = _render_banner_js(tenant_id, policy)
    return Response(
        content=js,
        media_type="application/javascript",
        headers={"Cache-Control": "public, max-age=300"},
    )


def _render_banner_js(tenant_id: str, policy: dict[str, Any]) -> str:
    payload = json.dumps({"tenant_id": tenant_id, "policy": policy})
    # Self-contained, no dependencies. Persists choice in localStorage and
    # POSTs to /api/consent/cookies if a Bastionary token is present.
    return (
        "(function(){\n"
        "  var CFG = " + payload + ";\n"
        "  var KEY = 'bastionary_cookie_consent_' + CFG.tenant_id;\n"
        "  try { if (localStorage.getItem(KEY)) return; } catch (e) {}\n"
        "  var bar = document.createElement('div');\n"
        "  bar.setAttribute('role','dialog');\n"
        "  bar.setAttribute('aria-label','Cookie consent');\n"
        "  bar.style.cssText = 'position:fixed;left:0;right:0;bottom:0;z-index:2147483647;"
        "background:#0b0d10;color:#e6e6e6;padding:16px;border-top:1px solid #2a2f36;"
        "font:14px/1.4 system-ui,sans-serif';\n"
        "  var msg = document.createElement('div');\n"
        "  msg.textContent = CFG.policy.banner_text;\n"
        "  msg.style.cssText='margin-bottom:8px';\n"
        "  bar.appendChild(msg);\n"
        "  var row = document.createElement('div');\n"
        "  row.style.cssText='display:flex;gap:8px;flex-wrap:wrap;align-items:center';\n"
        "  (CFG.policy.categories||[]).forEach(function(c){\n"
        "    var lab = document.createElement('label');\n"
        "    lab.style.cssText='display:flex;gap:4px;align-items:center';\n"
        "    var cb = document.createElement('input');\n"
        "    cb.type='checkbox'; cb.value=c.key; cb.checked=true;\n"
        "    if (c.required) cb.disabled=true;\n"
        "    lab.appendChild(cb);\n"
        "    var t = document.createElement('span'); t.textContent=c.name;\n"
        "    lab.appendChild(t); row.appendChild(lab);\n"
        "  });\n"
        "  function send(choices){\n"
        "    try { localStorage.setItem(KEY, JSON.stringify({choices:choices,version:CFG.policy.version})); } catch(e){}\n"
        "    try {\n"
        "      var tok = (localStorage.getItem('bastionary_token')||sessionStorage.getItem('bastionary_token'));\n"
        "      if (tok) {\n"
        "        fetch('/api/consent/cookies',{method:'POST',headers:{'Content-Type':'application/json','Authorization':'Bearer '+tok},"
        "body:JSON.stringify({tenant_id:CFG.tenant_id,choices:choices,version:CFG.policy.version})}).catch(function(){});\n"
        "      }\n"
        "    } catch(e){}\n"
        "    bar.remove();\n"
        "  }\n"
        "  function collect(){\n"
        "    var out={}; row.querySelectorAll('input[type=checkbox]').forEach(function(cb){out[cb.value]=cb.checked;}); return out;\n"
        "  }\n"
        "  var accept = document.createElement('button');\n"
        "  accept.textContent='Accept selected';\n"
        "  accept.style.cssText='padding:6px 12px;background:#2563eb;color:#fff;border:0;border-radius:4px;cursor:pointer';\n"
        "  accept.addEventListener('click',function(){send(collect());});\n"
        "  row.appendChild(accept);\n"
        "  var allow = document.createElement('button');\n"
        "  allow.textContent='Accept all';\n"
        "  allow.style.cssText='padding:6px 12px;background:#10b981;color:#fff;border:0;border-radius:4px;cursor:pointer';\n"
        "  allow.addEventListener('click',function(){\n"
        "    var o={}; (CFG.policy.categories||[]).forEach(function(c){o[c.key]=true;}); send(o);\n"
        "  });\n"
        "  row.appendChild(allow);\n"
        "  if (CFG.policy.policy_url){\n"
        "    var lnk=document.createElement('a'); lnk.href=CFG.policy.policy_url; lnk.textContent='Privacy policy';\n"
        "    lnk.style.cssText='color:#93c5fd;margin-left:8px'; row.appendChild(lnk);\n"
        "  }\n"
        "  bar.appendChild(row);\n"
        "  document.body.appendChild(bar);\n"
        "})();\n"
    )
