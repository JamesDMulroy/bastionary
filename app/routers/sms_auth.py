"""SMS authentication routes — send/verify codes and manage SMS MFA enrollment.

Delegates all logic to services.sms_mfa which uses Twilio in production
and a logged dev-fallback when credentials are not configured.
"""

from __future__ import annotations

import services.sms_mfa as sms_svc
from database import get_db
from fastapi import APIRouter, Depends
from middleware.auth import require_user
from models.user import User
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from utils.errors import BastionError, error_response, internal_message, success_response

router = APIRouter(prefix="/sms", tags=["mfa"])


class SendCodeRequest(BaseModel):
    phone_number: str | None = Field(None, min_length=6, max_length=32,
                                      description="E.164 phone number. Omit to use enrolled number.")


class VerifyCodeRequest(BaseModel):
    code: str = Field(..., min_length=4, max_length=8)


class EnrollRequest(BaseModel):
    phone_number: str = Field(..., min_length=6, max_length=32,
                               description="E.164 phone number to enroll (e.g. +14155552671)")


class ConfirmEnrollRequest(BaseModel):
    code: str = Field(..., min_length=4, max_length=8)


@router.post("/send-code")
async def send_code(
    body: SendCodeRequest,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Send an SMS OTP to the current user's registered phone number.

    If phone_number is provided it overrides the enrolled number (useful during
    enrollment before the number is confirmed).
    """
    try:
        result = await sms_svc.send_code(db, user.id, phone_number=body.phone_number)
        await db.commit()
        return success_response("SMS.SEND_CODE", result)
    except BastionError as e:
        return error_response("SMS.SEND_CODE", e.code, e.message)
    except Exception as e:
        return error_response("SMS.SEND_CODE", "INTERNAL_ERROR", internal_message("SMS.SEND_CODE", e))


@router.post("/verify-code")
async def verify_code(
    body: VerifyCodeRequest,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Verify an SMS OTP code for the current user."""
    try:
        verified = await sms_svc.verify_code(db, user.id, body.code)
        await db.commit()
        return success_response("SMS.VERIFY_CODE", {"verified": verified})
    except BastionError as e:
        return error_response("SMS.VERIFY_CODE", e.code, e.message)
    except Exception as e:
        return error_response("SMS.VERIFY_CODE", "INTERNAL_ERROR", internal_message("SMS.VERIFY_CODE", e))


@router.post("/enroll")
async def enroll_phone(
    body: EnrollRequest,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Register a phone number for SMS MFA and send a verification code."""
    try:
        result = await sms_svc.enroll_phone(db, user.id, body.phone_number)
        await db.commit()
        return success_response("SMS.ENROLL", result)
    except BastionError as e:
        return error_response("SMS.ENROLL", e.code, e.message)
    except Exception as e:
        return error_response("SMS.ENROLL", "INTERNAL_ERROR", internal_message("SMS.ENROLL", e))


@router.post("/confirm-enrollment")
async def confirm_enrollment(
    body: ConfirmEnrollRequest,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Complete phone enrollment by verifying the code sent during /enroll."""
    try:
        result = await sms_svc.confirm_enrollment(db, user.id, body.code)
        await db.commit()
        return success_response("SMS.CONFIRM_ENROLLMENT", result)
    except BastionError as e:
        return error_response("SMS.CONFIRM_ENROLLMENT", e.code, e.message)
    except Exception as e:
        return error_response("SMS.CONFIRM_ENROLLMENT", "INTERNAL_ERROR", internal_message("SMS.CONFIRM_ENROLLMENT", e))


@router.get("/status")
async def mfa_status(
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Return SMS MFA enrollment status for the current user."""
    try:
        result = await sms_svc.get_mfa_status(db, user.id)
        return success_response("SMS.STATUS", result)
    except BastionError as e:
        return error_response("SMS.STATUS", e.code, e.message)
    except Exception as e:
        return error_response("SMS.STATUS", "INTERNAL_ERROR", internal_message("SMS.STATUS", e))
