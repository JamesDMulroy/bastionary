from pydantic import BaseModel

class EmailRequest(BaseModel):
    email: str
    body: str

class EmailResponse(BaseModel):
    success: bool

class EmailConfig(BaseModel):
    host: str
    port: int
    username: str
    password: str
