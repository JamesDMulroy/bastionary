"""Email OTP routes — request and verify one-time codes."""

from fastapi import APIRouter, Depends
from pydantic import BaseModel, EmailStr
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from utils.errors import BastionError, error_response, success_response
import services.email_otp as otp_svc
import services.email_sender as email_svc

router = APIRouter(prefix="/auth/otp", tags=["auth", "otp"])


class OTPRequest(BaseModel):
    email: EmailStr


class OTPVerify(BaseModel):
    email: EmailStr
    code: str


@router.post("/request")
async def request_otp(body: OTPRequest, db: AsyncSession = Depends(get_db)):
    """Request a 6-digit OTP code sent to the given email.

    In dev mode, the code is returned directly. In production, it's sent via email.
    """
    try:
        code = await otp_svc.create_otp(db, body.email)
        # Send OTP via email (logs only if BASTION_SMTP_ENABLED=false)
        email_svc.send_otp_email(body.email, code)
        from config import get_settings
        response_data: dict = {
            "message": "OTP sent to your email",
            "expires_in_minutes": 10,
        }
        # Only include code in debug mode — NEVER in production
        if get_settings().debug:
            response_data["code"] = code
        return success_response("AUTH.OTP_REQUEST", response_data)
    except BastionError as e:
        return error_response("AUTH.OTP_REQUEST", e.code, e.message)


@router.post("/verify")
async def verify_otp(body: OTPVerify, db: AsyncSession = Depends(get_db)):
    """Verify an OTP code and log in. Returns JWT tokens on success."""
    try:
        result = await otp_svc.otp_login(db, body.email, body.code)
        return success_response("AUTH.OTP_LOGIN", result)
    except BastionError as e:
        return error_response("AUTH.OTP_LOGIN", e.code, e.message)
