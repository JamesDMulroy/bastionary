from pydantic import BaseModel


class ConsentCreateTypeParams(BaseModel):
    code: str
    name: str
    description: str = ""
    required: bool = False


class ConsentListTypesParams(BaseModel):
    pass


class ConsentRecordParams(BaseModel):
    consent_code: str
    granted: bool


class ConsentGetUserParams(BaseModel):
    user_id: str | None = None


class ConsentUpdateTypeParams(BaseModel):
    code: str
    name: str | None = None
    description: str | None = None
    required: bool | None = None


class ConsentDeleteTypeParams(BaseModel):
    code: str


class ConsentHistoryParams(BaseModel):
    user_id: str | None = None
    consent_code: str | None = None
    limit: int = 50
