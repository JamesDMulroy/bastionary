"""
from pydantic import BaseModel, Field, validator, Schema

class ClientCredentialsSchema(BaseModel):
    client_id: str
    client_secret: str

class ScopeSchema(BaseModel):
    id: int
    name: str

class ClientSchema(BaseModel):
    client_id: str
    client_secret: str
    client_name: str
    scope: list[ScopeSchema] = []

class OIDCConsentConfigSchema(BaseModel):
    client_id: str
    redirect_uri: str
    client_name: str
    scope: list[ScopeSchema] = []
    client_credentials: ClientCredentialsSchema

class OIDCConsentRequestSchema(BaseModel):
    client_id: str
    client_name: str
    scope: list[ScopeSchema]
    client_credentials: ClientCredentialsSchema

class OIDCConsentResponseSchema(BaseModel):
    client_id: str
    client_name: str
    scope: list[ScopeSchema]
    client_credentials: ClientCredentialsSchema
    user_consent: bool = False
    user_consent_date: str = ""
    user_consent_ip: str = ""
    user_consent_user_agent: str = ""
    user_consent_user_id: str = ""
    user_consent_user_name: str = ""

class OIDCConsentRequestWithUserDetailsSchema(BaseModel):
    client_id: str
    client_name: str
    scope: list[ScopeSchema]
    client_credentials: ClientCredentialsSchema
    user_id: str
    user_name: str
    user_agent: str
    user_ip: str
    user_date: str
    user_consent: bool = False
    user_consent_date: str = ""
    user_consent_ip: str = ""
    user_consent_user_id: str = ""
    user_consent_user_agent: str = ""
    user_consent_user_name: str = ""
"""
