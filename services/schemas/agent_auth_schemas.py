from pydantic import BaseModel, BaseSettings

class AgentAuthRequest(BaseModel):
    username: str
    password: str

class AgentAuthConfig(BaseSettings):
    auth_url: str = Field(str, default="https://example.com/auth")
    auth_token: str
    auth_user: str

class AgentAuthResponse(BaseModel):
    auth_token: str
    auth_user: str
    auth_url: str

    class Config:
        allow_population_by_field_name = True
