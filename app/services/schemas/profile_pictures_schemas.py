from pydantic import BaseModel, UUID4
from typing import List

class Picture(BaseModel):
    picture_id: int
    picture_name: str

class PictureResponse(BaseModel):
    picture: Picture

class ProfilePicture(BaseModel):
    id: UUID4
    pictures: List[Picture]
    user_profile_id: int

class ProfilePictureResponse(BaseModel):
    profile_picture: ProfilePicture

class ProfilePictureConfig(BaseModel):
    picture_name: str
    picture_url: str
    user_profile_id: int
