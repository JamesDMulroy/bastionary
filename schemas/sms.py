from pydantic import BaseModel


class SMSCodeParams(BaseModel):
    phone_number: str
    code: str | None = None
