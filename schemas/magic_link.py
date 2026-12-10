from pydantic import BaseModel


class MagicLinkSendParams(BaseModel):
    email: str


class MagicLinkVerifyParams(BaseModel):
    token: str
