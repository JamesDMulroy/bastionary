from pydantic import BaseModel

class GuestConversionRequest(BaseModel):
    guest_name: str
    source_language: str
    target_language: str

class GuestConversionConfig(BaseModel):
    api_key: str
    base_url: str

class GuestConversionResponse(BaseModel):
    guest_name: str
    source_language: str
    target_language: str
    result: str
    errors: list[str]
