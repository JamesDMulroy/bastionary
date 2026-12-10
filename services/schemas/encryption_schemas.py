from pydantic import BaseModel
from typing import Optional

class KeyFormat(BaseModel):
    class Config:
        arbitrary_types_allowed = True

class EncryptedData(BaseModel):
    key_format: KeyFormat
    data: bytes

class EncryptRequest(BaseModel):
    data: bytes
    key: KeyFormat
    encrypted_data: Optional[EncryptedData]

class DecryptRequest(BaseModel):
    encrypted_data: EncryptedData
    key: KeyFormat
    output_format: Optional[str]
