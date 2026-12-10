from pydantic import BaseModel


class TokenRotateParams(BaseModel):
    old_token: str


class TokenRevokeFamilyParams(BaseModel):
    family_id: str
