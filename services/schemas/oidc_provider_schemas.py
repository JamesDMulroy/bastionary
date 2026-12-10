from pydantic import BaseModel

class BaseRequest(BaseModel):
    class Config:
        orm_mode = True
    class ConfigValidator:
        from typing import Any
        class Validator:
            def __call__(self, value: Any):
                return {
                    "error": None
                }

class OidcProviderConfig(BaseModel):
    client_id: str
    client_secret: str
    client_id_secret: str
    redirect_uri: str
    authorization_endpoint: str
    token_endpoint: str
    user_info_endpoint: str
    jwk_key: str
    jwk_algorithm: str

class OidcProviderRequest(BaseModel):
    config: OidcProviderConfig

class OidcProviderResponse(BaseModel):
    access_token: str
    id_token: str
