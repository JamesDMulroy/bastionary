# -*- coding: utf-8 -*-

from pydantic import BaseModel

class AuthnRequest(BaseModel):
    class Config:
        orm_db_model = "models.WebAuthnUser"

    type: str
    username: str
    realm: str

class AuthnResponse(BaseModel):
    class Config:
        orm_db_model = "models.WebAuthnUser"

    type: str
    username: str
    realm: str
    challenge: str
    client_id: str
    user_id: str
    signature: str
    signature_counter: int
    user_public_key: str
    user_public_key_counter: int
    server_public_key: str
    server_public_key_counter: int
    server_signature: str
    server_signature_counter: int
    assertion_id: str

class WebAuthnConfig(BaseModel):
    class Config:
        orm_db_model = "models.WebAuthnConfig"

    realm: str
    username: str
    key_rotation_interval: int
    max_user_id_length: int
