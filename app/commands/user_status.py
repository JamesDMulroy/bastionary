"""USER.SET_ACTIVE: an administrator disables an account, or enables it again.

Kept out of definitions.py, which may only shrink. Like FEEDBACK.*, it is not in the browser
SDK tables; the hosted users page calls it through the generic command endpoint.
"""
from __future__ import annotations

from schemas.user import UserOut, UserSetActiveParams
from services import user as user_svc

from commands.registry import registry


async def user_set_active(db, user, **params):
    target = await user_svc.set_user_active(db, user, params["user_id"], params["active"])
    return UserOut.model_validate(target).model_dump()


registry.register("USER.SET_ACTIVE", user_set_active, UserSetActiveParams, auth_required=True,
                  permissions=["user.manage"], description="Disable or re-enable a user account", category="USER")
