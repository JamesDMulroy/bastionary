from pydantic import BaseModel


class GDPRExportParams(BaseModel):
    user_id: str


class GDPRAnonymizeParams(BaseModel):
    user_id: str


class GDPRPurgeParams(BaseModel):
    pass
