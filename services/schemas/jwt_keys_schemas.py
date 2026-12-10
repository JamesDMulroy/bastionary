from pydantic import BaseModel

class JWTToken(BaseModel):
    token: str

class JWTKeys(BaseModel):
    access_keys: list[str]
    access_token: str
    secret_key: str

class JWTPayload(BaseModel):
    iss: str
    aud: str
    iat: float
    exp: float
    user_id: str
