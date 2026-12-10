# LicenseFile
from pydantic import BaseModel

class LicenseFileRequest(BaseModel):
    file_name: str
    file_contents: str
    encoding: str

class LicenseFileResponse(BaseModel):
    status: str
    file_name: str
    file_contents: str
    encoding: str

class LicenseConfig(BaseModel):
    file_name: str
    encoding: str
