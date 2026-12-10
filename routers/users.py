"""REST user routes."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from middleware.auth import require_user, require_superadmin, require_not_impersonating
from models.user import User
import services.user as user_svc
from schemas.user import UserOut, UserUpdateParams, ChangePasswordParams
from utils.errors import BastionError, error_response, success_response

router = APIRouter(prefix="/users", tags=["users"])

@router.get("/me")
async def get_me(user: User = Depends(require_user)):
    return success_response("USER.ME", UserOut.model_validate(user).model_dump())

@router.get("/search")
async def search_users(q: str = Query(...), page: int = Query(1), per_page: int = Query(20),
                        user: User = Depends(require_superadmin), db: AsyncSession = Depends(get_db)):
    try:
        result = await user_svc.search_users(db, q, page=page, per_page=per_page)
        result["items"] = [UserOut.model_validate(u).model_dump() for u in result["items"]]
        return success_response("USER.SEARCH", result)
    except BastionError as e:
        return error_response("USER.SEARCH", e.code, e.message)

@router.get("/{user_id}")
async def get_user(user_id: str, user: User = Depends(require_user), db: AsyncSession = Depends(get_db)):
    if str(user.id) != user_id and not getattr(user, 'is_superadmin', False):
        return error_response("USER.GET", "FORBIDDEN", "Access denied")
    try:
        target = await user_svc.get_user(db, user_id)
        return success_response("USER.GET", UserOut.model_validate(target).model_dump())
    except BastionError as e:
        return error_response("USER.GET", e.code, e.message)

@router.patch("/me")
async def update_me(body: UserUpdateParams, user: User = Depends(require_user), db: AsyncSession = Depends(get_db)):
    try:
        updated = await user_svc.update_user(db, user.id, self_service=True, **body.model_dump(exclude_none=True))
        return success_response("USER.UPDATE", UserOut.model_validate(updated).model_dump())
    except BastionError as e:
        return error_response("USER.UPDATE", e.code, e.message)

@router.post("/me/change-password")
async def change_password(body: ChangePasswordParams, user: User = Depends(require_user), _not_imp: User = Depends(require_not_impersonating), db: AsyncSession = Depends(get_db)):
    try:
        await user_svc.change_password(db, user.id, **body.model_dump())
        return success_response("USER.CHANGE_PASSWORD", {"changed": True})
    except BastionError as e:
        return error_response("USER.CHANGE_PASSWORD", e.code, e.message)

@router.get("/")
async def list_users(page: int = Query(1), per_page: int = Query(50), user: User = Depends(require_superadmin), db: AsyncSession = Depends(get_db)):
    try:
        result = await user_svc.list_users(db, page=page, per_page=per_page)
        result["items"] = [UserOut.model_validate(u).model_dump() for u in result["items"]]
        return success_response("USER.LIST", result)
    except BastionError as e:
        return error_response("USER.LIST", e.code, e.message)

@router.delete("/{user_id}")
async def delete_user(user_id: str, user: User = Depends(require_superadmin), db: AsyncSession = Depends(get_db)):
    try:
        await user_svc.delete_user(db, user_id)
        return success_response("USER.DELETE", {"deleted": True})
    except BastionError as e:
        return error_response("USER.DELETE", e.code, e.message)
