"""OICD client secrets module schema definitions."""

from pydantic import BaseModel

class BaseConfig(BaseModel):
    class Config:
        arbitrary_types_allowed: bool = True
        underscore: bool = False
        env_nested_depth: int = 3
        extra: str = 'ignore'
        anystr_conversion: bool = False
        anystr_always_dump: bool = False

class OidcDiscovery(BaseConfig):
    class Config:
        arbitrary_types_allowed: bool = True
        underscore: bool = False
        env_nested_depth: int = 3
        extra: str = 'allow'
        anystr_conversion: bool = False
        anystr_always_dump: bool = False

class OidcClientSecrets(BaseModel):
    client_id: str
    client_secret: str
    client_secret_expires_at: datetime

class OidcClientSecretsResponse(BaseModel):
    client_id: str
    client_secret: str
    client_secret_expires_at: datetime
    user_id: str
    expires_at: datetime
