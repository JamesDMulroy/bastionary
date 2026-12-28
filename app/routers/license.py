"""REST license routes — convenience wrappers over the command system."""
import logging

import services.license as license_svc
import services.license_machines as machine_svc
from database import get_db
from fastapi import APIRouter, Depends, Request
from middleware.auth import require_user
from models.user import User
from schemas.license import LicenseDeactivateRequest
from services.audit import log_command
from sqlalchemy.ext.asyncio import AsyncSession
from utils.client_ip import get_client_ip
from utils.errors import BastionError, error_response, success_response

router = APIRouter(prefix="/license", tags=["license"])


@router.post("/deactivate")
async def deactivate_license(
    body: LicenseDeactivateRequest,
    request: Request,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    try:
        result = await license_svc.deactivate_license(
            db,
            key=body.license_key,
            machine_fingerprint=body.device_id or "",
            requester=user,
        )
        await log_command(
            db, "LICENSE.DEACTIVATE", "success",
            user_id=user.id,
            params={"license_key": body.license_key, "device_id": body.device_id, "reason": body.reason},
            ip_address=get_client_ip(request, default=None),
            user_agent=request.headers.get("user-agent"),
        )
        return success_response("LICENSE.DEACTIVATE", {
            "success": True,
            "remaining_activations": result["activations_remaining"],
            "max_activations": result["activations_remaining"] + result["activation_count"],
        })
    except BastionError as e:
        try:
            await log_command(
                db, "LICENSE.DEACTIVATE", "error",
                user_id=user.id,
                params={"license_key": body.license_key, "device_id": body.device_id},
                error_message=e.message,
            )
        except Exception:
            logging.getLogger(__name__).debug("ignored error", exc_info=True)
        return error_response("LICENSE.DEACTIVATE", e.code, e.message)


@router.get("/{key}/machines")
async def list_license_machines(
    key: str,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """List all machines currently and previously activated for a license.

    Returns fingerprint, label, activated_at, deactivated_at for each record.
    """
    try:
        machines = await machine_svc.list_machines(db, key, user)
        return success_response("LICENSE.LIST_MACHINES", {
            "license_key": key,
            "machines": machines,
            "active_count": sum(1 for m in machines if m["is_active"]),
        })
    except BastionError as e:
        return error_response("LICENSE.LIST_MACHINES", e.code, e.message)


@router.delete("/{key}/machines/{fingerprint}")
async def deactivate_machine(
    key: str,
    fingerprint: str,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Deactivate a specific machine fingerprint from a license.

    Per-machine deactivation — only removes this machine, unlike global
    /license/deactivate which removes all activations.
    """
    try:
        result = await machine_svc.deactivate_machine(db, key, fingerprint, user)
        return success_response("LICENSE.DEACTIVATE_MACHINE", result)
    except BastionError as e:
        return error_response("LICENSE.DEACTIVATE_MACHINE", e.code, e.message)
