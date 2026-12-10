# """
# This schema defines the structure of data for the `social_unlink` module
# """
from pydantic import BaseModel

class SocialUnlinkRequest(BaseModel):
    class Config:
        orm = True
    user: str
    target_user: str

class SocialUnlinkResponse(BaseModel):
    class Config:
        orm = True
    success: bool

class SocialUnlinkConfig(BaseModel):
    class Config:
        orm = True
    module_name: str
    module_version: str
