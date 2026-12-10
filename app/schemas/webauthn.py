from pydantic import BaseModel


class WebAuthnRegisterOptionsParams(BaseModel):
    rp_id: str = "localhost"
    rp_name: str = "Bastionary"


class WebAuthnRegisterVerifyParams(BaseModel):
    challenge_id: str
    response: dict
    rp_id: str = "localhost"
    rp_origin: str = "http://localhost"
    device_name: str = ""


class WebAuthnLoginOptionsParams(BaseModel):
    user_id: str
    rp_id: str = "localhost"


class WebAuthnLoginVerifyParams(BaseModel):
    challenge_id: str
    credential_id: str
    response: dict
    rp_id: str = "localhost"
    rp_origin: str = "http://localhost"


class WebAuthnRevokeParams(BaseModel):
    credential_id: str
