from __future__ import annotations

from schemas.task12_patch import (
    AuditSearchParams,
    AuditStatsParams,
    DownloadPresignParams,
    InvalidateResetTokensParams,
    MfaRegenerateCodesParams,
    UserExportDataParams,
)
from services.task12_patch import (
    audit_search,
    audit_stats,
    download_presign,
    export_user_data,
    invalidate_reset_tokens,
    regenerate_mfa_recovery_codes,
)

from commands.definitions import (
    flag_create,
    flag_delete,
    flag_evaluate,
    flag_list,
    flag_override,
    flag_update,
)
from commands.registry import registry


async def audit_search_handler(db, user, **params):
    return await audit_search(db, **params)


async def audit_stats_handler(db, user, **params):
    return await audit_stats(db, **params)


async def download_presign_handler(db, user, **params):
    return await download_presign(db, user=user, **params)


async def mfa_regenerate_codes_handler(db, user, **params):
    user_id = params.get("user_id") or user.id
    return await regenerate_mfa_recovery_codes(db, user_id=user_id)


async def user_export_data_handler(db, user, **params):
    user_id = params.get("user_id") or user.id
    return await export_user_data(db, user_id=user_id,
                                  include_audit=params.get("include_audit", True),
                                  include_sessions=params.get("include_sessions", True))


async def invalidate_reset_tokens_handler(db, user, **params):
    return await invalidate_reset_tokens(user_id=params["user_id"], jti=params.get("jti"))


def register_task12_patch() -> None:
    # Singular FLAG aliases requested by FUNCTIONS.md
    registry.register("FLAG.CREATE", flag_create, auth_required=True, permissions=["sys.admin"], description="Alias of FLAGS.CREATE", category="FLAGS")
    registry.register("FLAG.LIST", flag_list, auth_required=True, description="Alias of FLAGS.LIST", category="FLAGS")
    registry.register("FLAG.EVALUATE", flag_evaluate, auth_required=True, description="Alias of FLAGS.EVALUATE", category="FLAGS")
    registry.register("FLAG.UPDATE", flag_update, auth_required=True, permissions=["sys.admin"], description="Alias of FLAGS.UPDATE", category="FLAGS")
    registry.register("FLAG.DELETE", flag_delete, auth_required=True, permissions=["sys.admin"], description="Alias of FLAGS.DELETE", category="FLAGS")
    registry.register("FLAG.OVERRIDE", flag_override, auth_required=True, permissions=["sys.admin"], description="Alias of FLAGS.OVERRIDE", category="FLAGS")

    registry.register("AUDIT.SEARCH", audit_search_handler, AuditSearchParams, auth_required=True, permissions=["audit.read"], description="Search audit logs by command, result, user, or error text", category="AUDIT")
    registry.register("AUDIT.STATS", audit_stats_handler, AuditStatsParams, auth_required=True, permissions=["audit.read"], description="Return audit log aggregate stats", category="AUDIT")
    registry.register("DOWNLOAD.PRESIGN", download_presign_handler, DownloadPresignParams, auth_required=True, description="Generate a short-lived presigned download URL", category="DOWNLOAD")
    registry.register("MFA.REGENERATE_CODES", mfa_regenerate_codes_handler, MfaRegenerateCodesParams, auth_required=True, description="Regenerate recovery codes for the current user", category="MFA")
    registry.register("USER.EXPORT_DATA", user_export_data_handler, UserExportDataParams, auth_required=True, description="Export a user's profile, sessions, and audit data", category="USER")
    registry.register("AUTH.INVALIDATE_RESET_TOKENS", invalidate_reset_tokens_handler, InvalidateResetTokensParams, auth_required=True, permissions=["sys.admin"], description="Invalidate outstanding reset tokens for a user", category="AUTH")
