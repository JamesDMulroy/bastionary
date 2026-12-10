"""Schemas for OAuth 2.0 Device Authorization Flow (RFC 8628)."""
from pydantic import BaseModel


class DeviceAuthorizeParams(BaseModel):
    client_id: str
    scope: str = "openid"


class DeviceVerifyUserCodeParams(BaseModel):
    user_code: str


class DeviceApproveParams(BaseModel):
    user_code: str


class DeviceDenyParams(BaseModel):
    user_code: str


class DeviceTokenPollParams(BaseModel):
    device_code: str
    client_id: str
