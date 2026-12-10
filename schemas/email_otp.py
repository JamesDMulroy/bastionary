from pydantic import BaseModel


class EmailOTPSendParams(BaseModel):
    email: str


class EmailOTPLoginParams(BaseModel):
    email: str
    code: str
