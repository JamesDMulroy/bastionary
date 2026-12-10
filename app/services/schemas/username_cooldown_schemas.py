# -*- coding: utf-8 -*-

from pydantic import BaseModel

class UsernameCooldown(BaseModel):
    username: str
    timestamp: int

class UsernameCooldownRequest(BaseModel):
    username: str

class UsernameCooldownResponse(BaseModel):
    username: str
    timestamp: int

class UsernameCooldownConfig(BaseModel):
    min_cooldown: int
    max_cooldown: int
