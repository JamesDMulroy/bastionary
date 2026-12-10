from __future__ import annotations

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from pydantic import BaseModel, Field

from services.haveibeenpwned import check_password
from services.geographic_session import GeographicSession, GeoLocation

router = APIRouter(prefix="/security", tags=["security"])


class PasswordBreachRequest(BaseModel):
    password: str = Field(min_length=1, max_length=4096)


class GeoValidateRequest(BaseModel):
    session_ip: str
    expected_location: str | None = None
    trusted_locations: list[str] = Field(default_factory=list)


class ImpossibleTravelRequest(BaseModel):
    previous: GeoLocation
    current: GeoLocation
    minutes_between: float = Field(gt=0)
    max_kmh: float = 950.0


@router.post("/check-password-breach")
async def check_password_breach(
    body: PasswordBreachRequest,
    admin: User = Depends(require_superadmin),
) -> dict[str, object]:
    result = await check_password(body.password)
    return result.to_dict()


@router.post("/geo-validate")
async def geo_validate(
    body: GeoValidateRequest,
    admin: User = Depends(require_superadmin),
) -> dict[str, object]:
    service = GeographicSession(set(body.trusted_locations))
    result = await service.validate_session_location(body.session_ip, body.expected_location)
    return result.to_dict()


@router.post("/impossible-travel")
async def impossible_travel(
    body: ImpossibleTravelRequest,
    admin: User = Depends(require_superadmin),
) -> dict[str, object]:
    service = GeographicSession()
    result = service.impossible_travel(body.previous, body.current, body.minutes_between, body.max_kmh)
    return result.to_dict()
