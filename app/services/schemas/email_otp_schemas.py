from pydantic import BaseModel

class EmailOtpRequest(BaseModel):
    subject: str
    body: str
    from_email: str
    to_email: str

class EmailOtpResponse(BaseModel):
    email: str
    token: str
    expiration: int
    issued_at: int

class EmailOtpConfig(BaseModel):
    server: str
    port: int
    username: str
    password: str
    subject: str
    body: str
    from_email: str
    to_email: str
