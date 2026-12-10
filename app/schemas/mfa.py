from pydantic import BaseModel


class MFASetupParams(BaseModel):
    pass


class MFAVerifyParams(BaseModel):
    code: str


class MFADisableParams(BaseModel):
    code: str


class MFAValidateParams(BaseModel):
    mfa_token: str
    code: str
