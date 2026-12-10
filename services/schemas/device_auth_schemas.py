from pydantic import BaseModel, UUID4, Secret

class DeviceAuthenticateRequest(BaseModel):
    id: UUID4 = Field()
    username: str = Field(max_length=32)
    password: str = Field(max_length=32)

class LoginResponse(BaseModel):
    id: UUID4
    token: str

class AuthConfig(BaseModel):
    secret: Secret
