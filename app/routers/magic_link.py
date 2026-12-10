"""Magic link auth routes — passwordless authentication."""

import logging

from fastapi import APIRouter, Depends
from pydantic import BaseModel, EmailStr
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from schemas.user import UserOut
from utils.errors import BastionError, error_response, success_response
import services.magic_link as magic_link_svc

logger = logging.getLogger("bastion.magic_link_router")

router = APIRouter(prefix="/auth/magic-link", tags=["auth"])


class MagicLinkSendParams(BaseModel):
    email: EmailStr
    code_challenge: str | None = None  # PKCE S256 challenge (optional)


class MagicLinkVerifyParams(BaseModel):
    token: str
    code_verifier: str | None = None  # PKCE code verifier


@router.post("/send")
async def send_magic_link(body: MagicLinkSendParams):
    try:
        token = magic_link_svc.generate_magic_link(str(body.email), code_challenge=body.code_challenge)
        # Send via email service (best-effort — never expose token in response)
        try:
            from services.email_service import send_magic_link_email
            from config import get_settings
            settings = get_settings()
            magic_url = f"{settings.app_url}/auth/magic-link/verify?token={token}"
            await send_magic_link_email(str(body.email), magic_url)
        except Exception:
            logger.exception("magic_link_email_failed email=%s", body.email)
        return success_response("AUTH.MAGIC_LINK_SEND", {"sent": True})
    except BastionError as e:
        return error_response("AUTH.MAGIC_LINK_SEND", e.code, e.message)


@router.post("/verify")
async def verify_magic_link(body: MagicLinkVerifyParams, db: AsyncSession = Depends(get_db)):
    try:
        result = await magic_link_svc.verify_magic_link(db, body.token, code_verifier=body.code_verifier)
        if result.get("user") is not None:
            result["user"] = UserOut.model_validate(result["user"]).model_dump()
        return success_response("AUTH.MAGIC_LINK_VERIFY", result)
    except BastionError as e:
        return error_response("AUTH.MAGIC_LINK_VERIFY", e.code, e.message)
