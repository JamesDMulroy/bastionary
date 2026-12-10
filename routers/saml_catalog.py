"""REST routes for the built-in SAML IdP catalog."""

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from middleware.auth import require_superadmin
from models.user import User
from services import enterprise_portal as portal_svc
from services import saml_catalog as catalog_svc
from utils.errors import BastionError, error_response, success_response

router = APIRouter(prefix="/saml/catalog", tags=["saml-catalog"])


class ApplyCatalogPresetRequest(BaseModel):
    org_id: str
    name: str
    preset_key: str
    variables: dict = {}
    overrides: dict = {}


@router.get("")
async def list_saml_catalog(user: User = Depends(require_superadmin)):
    return success_response("SAML.CATALOG.LIST", {"presets": catalog_svc.list_presets()})


@router.get("/{preset_key}")
async def get_saml_catalog_preset(preset_key: str, user: User = Depends(require_superadmin)):
    try:
        return success_response("SAML.CATALOG.GET", catalog_svc.get_preset(preset_key))
    except BastionError as e:
        return error_response("SAML.CATALOG.GET", e.code, e.message)


@router.post("/apply")
async def apply_saml_catalog_preset(
    body: ApplyCatalogPresetRequest,
    user: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    try:
        result = await portal_svc.configure_saml_connection_from_preset(
            db,
            org_id=body.org_id,
            name=body.name,
            preset_key=body.preset_key,
            variables=body.variables,
            overrides=body.overrides,
        )
        await db.commit()
        return success_response("SAML.CATALOG.APPLY", result)
    except BastionError as e:
        return error_response("SAML.CATALOG.APPLY", e.code, e.message)
