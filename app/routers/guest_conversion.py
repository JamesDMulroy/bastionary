"""Guest conversion router — upgrade anonymous guests to registered users."""

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from utils.errors import BastionError, error_response, success_response
from services.guest_conversion import convert_guest_to_user

router = APIRouter(prefix="/guest", tags=["guest"])


class ConvertGuestRequest(BaseModel):
    guest_token: str
    email: str
    username: str
    password: str
    display_name: str | None = None


@router.post("/convert")
async def convert_guest(
    body: ConvertGuestRequest,
    db: AsyncSession = Depends(get_db),
):
    """Convert a guest session to a full registered user account.

    Returns full auth tokens and the guest_id for data migration.
    """
    try:
        result = await convert_guest_to_user(db, **body.model_dump())
        return success_response("GUEST.CONVERT", result)
    except BastionError as e:
        return error_response("GUEST.CONVERT", e.code, e.message)
