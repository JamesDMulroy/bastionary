"""SMS authentication REST routes — send code, verify code, login via SMS."""

import services.sms_auth as sms_svc
from database import get_db
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from utils.errors import BastionError, error_response, internal_message, success_response

router = APIRouter(prefix="/auth/sms", tags=["sms-auth"])


class SMSSendRequest(BaseModel):
    phone: str = Field(..., min_length=6, max_length=32)


class SMSVerifyRequest(BaseModel):
    phone: str = Field(..., min_length=6, max_length=32)
    code: str = Field(..., min_length=4, max_length=8)


class SMSLoginRequest(BaseModel):
    phone: str = Field(..., min_length=6, max_length=32)
    code: str = Field(..., min_length=4, max_length=8)


@router.post("/send")
async def send_code(
    body: SMSSendRequest,
    db: AsyncSession = Depends(get_db),
):
    """Send a 6-digit SMS verification code to the given phone number."""
    try:
        result = await sms_svc.send_sms_code(db, body.phone)
        await db.commit()
        return success_response("SMS.SEND_CODE", result)
    except BastionError as e:
        return error_response("SMS.SEND_CODE", e.code, e.message)
    except Exception as e:
        return error_response("SMS.SEND_CODE", "INTERNAL_ERROR", internal_message("SMS.SEND_CODE", e))


@router.post("/verify")
async def verify_code(
    body: SMSVerifyRequest,
    db: AsyncSession = Depends(get_db),
):
    """Verify an SMS code (mark used). Returns {verified: true} on success."""
    try:
        verified = await sms_svc.verify_sms_code(db, body.phone, body.code)
        await db.commit()
        return success_response("SMS.VERIFY_CODE", {"verified": verified})
    except BastionError as e:
        return error_response("SMS.VERIFY_CODE", e.code, e.message)
    except Exception as e:
        return error_response("SMS.VERIFY_CODE", "INTERNAL_ERROR", internal_message("SMS.VERIFY_CODE", e))


@router.post("/login")
async def sms_login(
    body: SMSLoginRequest,
    db: AsyncSession = Depends(get_db),
):
    """Verify SMS code and issue a JWT session (creates user account if needed)."""
    try:
        result = await sms_svc.sms_login(db, body.phone, body.code)
        await db.commit()
        return success_response("SMS.LOGIN", result)
    except BastionError as e:
        return error_response("SMS.LOGIN", e.code, e.message)
    except Exception as e:
        return error_response("SMS.LOGIN", "INTERNAL_ERROR", internal_message("SMS.LOGIN", e))
