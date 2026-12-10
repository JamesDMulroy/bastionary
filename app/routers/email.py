"""REST routes for the multi-provider email registry.

Exposes read-only access to the registered email provider configs via
`services.email.router` (the in-process registry populated by adapter
auto-registration in `services.email.__init__`).
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from services import email as _email_pkg  # noqa: F401 — ensures adapters register
from services.email import router as email_registry
from utils.errors import BastionError, error_response, success_response

router = APIRouter(prefix="/email", tags=["email"])


@router.get("/providers")
async def list_email_providers(user: User = Depends(require_superadmin)):
    """List all registered email providers and their availability."""
    return success_response(
        "EMAIL.PROVIDERS.LIST",
        {"providers": email_registry.list_providers()},
    )


@router.get("/providers/{name}")
async def get_email_provider(name: str, user: User = Depends(require_superadmin)):
    """Return one email provider's config (404 if not registered)."""
    for entry in email_registry.list_providers():
        if entry["name"] == name:
            return success_response("EMAIL.PROVIDERS.GET", entry)
    try:
        # Surface registry's own ValidationError for a consistent error envelope.
        email_registry.get_provider(name)
    except BastionError as e:
        return error_response("EMAIL.PROVIDERS.GET", e.code, e.message)
    return error_response(
        "EMAIL.PROVIDERS.GET",
        "NOT_FOUND",
        f"Email provider '{name}' is not registered.",
    )
