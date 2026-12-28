from fastapi.responses import JSONResponse
from services import audit as audit_service
from services.keep_names import KeepNameError, check_tenant_id
from services.keep_storage import KeepError
from utils.errors import public_message


def resolve_tenant(user, tenant: str | None) -> str:
    tenant_id = tenant or str(user.id)
    check_tenant_id(tenant_id)
    return tenant_id


def keep_error(exc) -> JSONResponse:
    if isinstance(exc, KeepNameError):
        return JSONResponse(
            status_code=400,
            content={"error": "BAD_NAME", "message": public_message(exc, "Invalid name"), "field": exc.field},
        )
    if isinstance(exc, KeepError):
        return JSONResponse(
            status_code=exc.status,
            content={"error": exc.code, "message": exc.message},
        )
    raise exc


async def audit(
    db,
    request,
    action,
    *,
    user,
    result,
    params,
    error=None,
):
    await audit_service.log_command(
        db,
        f"KEEP.{action}",
        result,
        user_id=str(user.id),
        params=params,
        error_message=error,
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    await db.commit()
