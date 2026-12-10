from pydantic import BaseModel
from typing import Union

class Request(BaseModel):
    name: str
    url: str
    headers: dict[str, str]
    payload: str

class Response(BaseModel):
    name: str
    status: int
    headers: dict[str, str]
    payload: str

class Config(BaseModel):
    timeout: Union[int, float]
    retry: int
