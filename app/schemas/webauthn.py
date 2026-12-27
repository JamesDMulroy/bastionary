from pydantic import BaseModel

# rp_id and rp_origin are never accepted from the client: services/webauthn_rp.py.


class WebAuthnRegisterOptionsParams(BaseModel):
    rp_name: str = "Bastionary"


class WebAuthnRegisterVerifyParams(BaseModel):
    challenge_id: str
    response: dict
    device_name: str = ""


class WebAuthnLoginOptionsParams(BaseModel):
    # One of the two: a user id, or the email typed on a sign-in page.
    user_id: str = ""
    email: str = ""


class WebAuthnLoginVerifyParams(BaseModel):
    challenge_id: str
    credential_id: str
    response: dict
    user_id: str = ""
    # True on a sign-in page: a verified passkey then starts a session.
    sign_in: bool = False


class WebAuthnRevokeParams(BaseModel):
    credential_id: str
