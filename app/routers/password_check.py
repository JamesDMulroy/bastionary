"""Password strength check and breach detection routes."""

from fastapi import APIRouter
from pydantic import BaseModel
from services.password_strength import score_password, validate_password
from utils.errors import error_response, internal_message, success_response

router = APIRouter(prefix="/password", tags=["auth"])


class PasswordCheckRequest(BaseModel):
    password: str
    check_breach: bool = False


@router.post("/check")
async def check_password_strength(body: PasswordCheckRequest):
    """Check password strength and optionally check against breach databases.
    No auth required — used during registration flow."""
    try:
        if body.check_breach:
            result = await validate_password(body.password, check_hibp=True)
        else:
            result = score_password(body.password)
        return success_response("PASSWORD.CHECK", result)
    except Exception as e:
        return error_response("PASSWORD.CHECK", "CHECK_FAILED", internal_message("PASSWORD.CHECK", e))
