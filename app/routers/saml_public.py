"""Public SAML 2.0 endpoints at /saml/* mapping to existing SAML service."""

from database import get_db
from fastapi import APIRouter, Depends, Request
from fastapi.responses import RedirectResponse, Response
from schemas.user import UserOut
from services.saml_auth import get_saml_config_for_app
from services.saml_service import SAMLError
from services.saml_service import get_metadata as svc_get_metadata
from services.saml_service import initiate_login as svc_initiate_login
from services.saml_service import process_acs as svc_process_acs
from sqlalchemy.ext.asyncio import AsyncSession
from utils.errors import BastionError, error_response, success_response
from utils.redirect_safety import is_safe_return_url, saml_return_url_allowlist

router = APIRouter(prefix="/saml", tags=["saml"])


@router.get("/metadata")
async def metadata(app_id: str | None = None, db: AsyncSession = Depends(get_db)):
    try:
        xml = await svc_get_metadata(db, app_id)
        return Response(content=xml, media_type="application/xml")
    except BastionError as e:
        return error_response("SAML.METADATA", e.code, e.message)


@router.post("/login")
async def login(body: dict, db: AsyncSession = Depends(get_db)):
    try:
        app_id = body.get("app_id")
        relay_state = body.get("relay_state", "")
        if not app_id:
            raise SAMLError("Missing app_id")
        request_id, redirect_url = await svc_initiate_login(db, app_id, relay_state)
        return success_response("SAML.LOGIN", {"request_id": request_id, "redirect_url": redirect_url})
    except BastionError as e:
        return error_response("SAML.LOGIN", e.code, e.message)


@router.post("/acs")
async def acs(request: Request, db: AsyncSession = Depends(get_db)):
    try:
        result = await svc_process_acs(db, request)
        return_url = result.pop("return_url", "")
        if return_url:
            # SECURITY: the return target is derived from the attacker-influenced
            # RelayState. Validate it against a server-controlled allowlist before
            # redirecting with tokens, otherwise an attacker can exfiltrate the
            # access/refresh tokens to an arbitrary host (account takeover).
            form = await request.form()
            relay_state = form.get("RelayState", "")
            app_id = ""
            if relay_state:
                if ":" in relay_state and not relay_state.startswith("http"):
                    app_id = relay_state.split(":", 1)[0]
                elif not relay_state.startswith("http"):
                    app_id = relay_state
            cfg = await get_saml_config_for_app(db, app_id) if app_id else None
            if not is_safe_return_url(return_url, saml_return_url_allowlist(cfg)):
                raise SAMLError("RelayState return_url is not an allowed redirect target")
            base = return_url.split("#", 1)[0]
            url = f"{base}#access_token={result['access_token']}&refresh_token={result['refresh_token']}"
            return RedirectResponse(url=url, status_code=302)
        result["user"] = UserOut.model_validate(result["user"]).model_dump()
        return success_response("SAML.ACS", result)
    except SAMLError as e:
        return error_response("SAML.ACS", e.code, e.message)
    except BastionError as e:
        return error_response("SAML.ACS", e.code, e.message)
