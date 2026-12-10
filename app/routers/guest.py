from fastapi import APIRouter, Request
from slowapi import Limiter
from slowapi.util import get_remote_address
from utils.errors import BastionError, error_response, success_response
import services.guest_auth as guest_svc

router = APIRouter(prefix="/auth/guest", tags=["auth", "guest"])
limiter = Limiter(key_func=get_remote_address)

@limiter.limit("5/minute")
@router.post("/token")
async def create_guest_token(request: Request):
    try:
        result = guest_svc.create_guest_token()
        return success_response("AUTH.GUEST_TOKEN", result)
    except BastionError as e:
        return error_response("AUTH.GUEST_TOKEN", e.code, e.message)
