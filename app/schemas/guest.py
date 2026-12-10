from pydantic import BaseModel


class GuestConvertParams(BaseModel):
    guest_token: str
    email: str
    username: str
    password: str
    display_name: str | None = None
