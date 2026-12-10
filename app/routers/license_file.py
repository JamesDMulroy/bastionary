"""License file (.lic) generation and verification routes."""

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from database import get_db
from middleware.auth import require_user
from models.user import User
from models.license import License
from services.license_file import generate_license_file, verify_license_file
from utils.errors import BastionError, NotFoundError, error_response, success_response

router = APIRouter(prefix="/license-file", tags=["licensing"])


class GenerateRequest(BaseModel):
    license_key: str


class VerifyRequest(BaseModel):
    content: str


@router.post("/generate")
async def generate_lic(
    body: GenerateRequest,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Generate a .lic file for a license key owned by the current user."""
    try:
        result = await db.execute(
            select(License).where(License.key == body.license_key, License.user_id == user.id)
        )
        lic = result.scalar_one_or_none()
        if not lic:
            raise NotFoundError("License not found or not owned by you")

        content = generate_license_file(
            license_key=lic.key,
            user_email=user.email,
            product_slug=lic.app_id,
            tier=lic.tier,
            max_activations=lic.max_activations,
            expires_at=lic.expires_at.isoformat() if lic.expires_at else None,
            metadata=lic.metadata_json,
        )
        return success_response("LICENSE_FILE.GENERATE", {
            "content": content,
            "filename": f"{lic.key}.lic",
        })
    except BastionError as e:
        return error_response("LICENSE_FILE.GENERATE", e.code, e.message)


@router.post("/verify")
async def verify_lic(body: VerifyRequest):
    """Verify a .lic file's signature and expiry."""
    valid, payload = verify_license_file(body.content)
    return success_response("LICENSE_FILE.VERIFY", {
        "valid": valid,
        "payload": payload,
    })
