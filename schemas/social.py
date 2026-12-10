from pydantic import BaseModel


class SocialAuthUrlParams(BaseModel):
    provider: str
    redirect_uri: str


class SocialCallbackParams(BaseModel):
    provider: str
    code: str
    redirect_uri: str
