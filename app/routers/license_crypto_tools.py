from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from middleware.auth import require_superadmin
from models.user import User
from services.license_crypto import generate_rsa_keypair, rsa_sign_license, rsa_verify_license

router = APIRouter(prefix="/license-crypto", tags=["licensing"])

class SignLicenseRequest(BaseModel):
    license_data: dict
    private_key_pem: str

class VerifyLicenseRequest(BaseModel):
    token: str
    public_key_pem: str

@router.post("/rsa/keypair")
def create_keypair(user: User = Depends(require_superadmin)) -> dict[str, str]:
    return generate_rsa_keypair()

@router.post("/rsa/sign")
def sign_license(body: SignLicenseRequest, user: User = Depends(require_superadmin)) -> dict[str, str]:
    return {"token": rsa_sign_license(body.license_data, body.private_key_pem)}

@router.post("/rsa/verify")
def verify_license(body: VerifyLicenseRequest, user: User = Depends(require_superadmin)) -> dict[str, object]:
    payload = rsa_verify_license(body.token, body.public_key_pem)
    return {"valid": payload is not None, "payload": payload}
