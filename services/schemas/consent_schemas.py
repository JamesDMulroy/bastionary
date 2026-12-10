# pylint: disable = all

from pydantic import BaseModel

class Request(BaseModel):
    user_id: str
    consent: str
    consent_date: str

class Response(BaseModel):
    message: str

class Config(BaseModel):
    debug: bool = False
    log_level: str = 'INFO'
