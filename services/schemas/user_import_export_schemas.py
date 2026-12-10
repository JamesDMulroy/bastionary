from pydantic import BaseModel
from typing import Optional

class UserExportRequest(BaseModel):
    username: str
    password: Optional[str]
    email: str
    role_id: Optional[str]

class UserExportResponse(BaseModel):
    user: UserExportRequest

class UserImportRequest(BaseModel):
    username: str
    password: str
    email: str
    role_id: str

class UserImportResponse(BaseModel):
    user: UserImportRequest
