# -*- coding: utf-8 -*-

from pydantic import BaseModel


class SAMLAuthConfig(BaseModel):
    username: str
    password: str
    client_id: str
    client_secret: str
    token_url: str
    token_api_url: str
    token_bearer: str
    token_bearer_api_url: str

class SAMLAuthRequest(BaseModel):
    user_id: str
    client_id: str

class SAMLAuthResponse(BaseModel):
    access_token: str
    expires_in: int

class SAMLAuthError(BaseModel):
    status: int
    code: str
    message: str
