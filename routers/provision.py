"""One-click provisioning for Bastionary cloud customers.

POST /api/provision/setup  — creates an OIDC client + API key + provisioned_apps record in one shot.
GET  /api/provision/my-apps — lists the current user's provisioned apps.
"""

import hashlib
import json
import re
import secrets
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from config import get_settings
from database import get_db
from middleware.auth import require_user
from models.audit import ApiKey
from models.user import User
from utils.errors import BastionError, error_response, success_response

router = APIRouter(prefix="/provision", tags=["provision"])


def _oidc_issuer() -> str:
    """Read OIDC issuer URL from settings (P2.12: never hardcode)."""
    return get_settings().app_url


# ── Request schema ────────────────────────────────────────────────────────────

class ProvisionSetupParams(BaseModel):
    app_name: str = Field(..., min_length=1, max_length=128)
    redirect_uris: list[str] = Field(..., min_length=1)
    scopes: str = Field(default="openid profile email")


# ── Helpers ───────────────────────────────────────────────────────────────────

def _slugify(name: str) -> str:
    slug = name.lower().strip()
    slug = re.sub(r"[^a-z0-9]+", "-", slug)
    return slug.strip("-")[:48]


def _sha256(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


# ── Endpoints ─────────────────────────────────────────────────────────────────

@router.post("/setup")
async def provision_setup(
    body: ProvisionSetupParams,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    try:
        # ── 1. OIDC client ────────────────────────────────────────────────────
        client_id = f"{_slugify(body.app_name)}-{str(uuid.uuid4())[:8]}"
        client_secret = secrets.token_urlsafe(40)
        client_secret_hash = _sha256(client_secret)
        oidc_client_row_id = str(uuid.uuid4())

        await db.execute(
            text(
                "INSERT INTO oidc_clients "
                "(id, client_id, client_secret_hash, client_name, redirect_uris, "
                "scopes, enabled, require_consent) "
                "VALUES (:id, :client_id, :client_secret_hash, :client_name, "
                ":redirect_uris, :scopes, :enabled, :require_consent)"
            ),
            {
                "id": oidc_client_row_id,
                "client_id": client_id,
                "client_secret_hash": client_secret_hash,
                "client_name": body.app_name,
                "redirect_uris": json.dumps(body.redirect_uris),
                "scopes": body.scopes,
                "enabled": True,
                "require_consent": False,
            },
        )

        # ── 2. API key ────────────────────────────────────────────────────────
        raw_key = f"bk_{secrets.token_urlsafe(32)}"
        key_hash = _sha256(raw_key)
        key_prefix = raw_key[:8]
        api_key_id = str(uuid.uuid4())

        api_key_obj = ApiKey(
            id=api_key_id,
            user_id=user.id,
            key_prefix=key_prefix,
            key_hash=key_hash,
            name=f"{body.app_name} — provisioned key",
            scopes=["read", "write"],
            is_active=True,
        )
        db.add(api_key_obj)
        await db.flush()

        # ── 3. provisioned_apps record ────────────────────────────────────────
        await db.execute(
            text(
                "INSERT INTO provisioned_apps "
                "(id, user_id, app_name, client_id, api_key_id, created_at) "
                "VALUES (:id, :user_id, :app_name, :client_id, :api_key_id, :created_at)"
            ),
            {
                "id": str(uuid.uuid4()),
                "user_id": user.id,
                "app_name": body.app_name,
                "client_id": client_id,
                "api_key_id": api_key_id,
                "created_at": datetime.now(timezone.utc).replace(tzinfo=None),
            },
        )

        return success_response("PROVISION.SETUP", {
            "app_name": body.app_name,
            "client_id": client_id,
            "client_secret": client_secret,
            "api_key": raw_key,
            "oidc_issuer": _oidc_issuer(),
            "authorize_url": f"{_oidc_issuer()}/api/oidc/authorize",
            "token_url": f"{_oidc_issuer()}/api/oidc/token",
            "userinfo_url": f"{_oidc_issuer()}/api/oidc/userinfo",
            "redirect_uris": body.redirect_uris,
        })

    except BastionError as e:
        return error_response("PROVISION.SETUP", e.code, e.message)
    except Exception as e:
        return error_response("PROVISION.SETUP", "PROVISION_FAILED", str(e))


@router.get("/my-apps")
async def list_my_apps(
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    try:
        result = await db.execute(
            text(
                "SELECT app_name, client_id, created_at "
                "FROM provisioned_apps "
                "WHERE user_id = :user_id "
                "ORDER BY created_at DESC"
            ),
            {"user_id": user.id},
        )
        rows = result.mappings().all()
        apps = [
            {
                "app_name": row["app_name"],
                "client_id": row["client_id"],
                "created_at": row["created_at"].isoformat()
                if hasattr(row["created_at"], "isoformat")
                else row["created_at"],
            }
            for row in rows
        ]
        return success_response("PROVISION.MY_APPS", {"apps": apps})

    except BastionError as e:
        return error_response("PROVISION.MY_APPS", e.code, e.message)
    except Exception as e:
        return error_response("PROVISION.MY_APPS", "FETCH_FAILED", str(e))
