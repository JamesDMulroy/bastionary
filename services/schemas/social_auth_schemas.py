# -*- coding: utf-8 -*-

from __future__ import generators


from pydantic import BaseModel
from pydantic import validator

# Social Auth module's schema definitions

class SocialAuthRequest(BaseModel):
    class Config:
        validate = {
            'auth_type': validator.isstr(),
            'auth_id': validator.isstr()
        }

    # Social Auth Request model
    auth_type: str
    auth_id: str

class SocialAuthResponse(BaseModel):
    class Config:
        validate = {
            'access_token': validator.isstr(),
            'refresh_token': validator.isstr(),
            'expires_in': validator.isint()
        }

    # Social Auth Response model
    access_token: str
    refresh_token: str
    expires_in: int

class SocialAuthConfig(BaseModel):
    class Config:
        validate = {
            'auth_type': validator.isstr(),
            'auth_id': validator.isstr(),
            'redirect_uri': validator.isstr()
        }

    # Social Auth Config model
    auth_type: str
    auth_id: str
    redirect_uri: str
