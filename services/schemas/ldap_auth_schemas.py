from pydantic import BaseModel

class LdapAuthRequest(BaseModel):
    username: str
    password: str

class LdapAuthResponse(BaseModel):
    success: bool
    reason: str

class LdapAuthConfig(BaseModel):
    baseDn: str
    bindDn: str
    bindPassword: str
    port: int
