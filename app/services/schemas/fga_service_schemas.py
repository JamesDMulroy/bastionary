"""
from pydantic import BaseModel
from typing import Optional

class FgaRequest(BaseModel):
    name: str
    description: str
    url: str
    method: str
    params: Optional[str]

class FgaResponse(BaseModel):
    message: str

class FgaConfig(BaseModel):
    endpoint: str
    timeout: int
    retries: int
    headers: dict
    auth: str
    body: dict

class FgaService(BaseModel):
    name: str
    description: str
    url: str
    config: FgaConfig
    requests: list[FgaRequest]
    responses: list[FgaResponse]
    """
