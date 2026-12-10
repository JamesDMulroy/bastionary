# -*- coding: utf-8 -*-

from typing import List

class BreachedPasswordDBRequest(BaseModel):
    class Config:
        use_union = True
    password_list: List[str]
    username: str

class BreachedPasswordDBResponse(BaseModel):
    class Config:
        use_union = True
    password_list: List[str]
    username: str

class BreachedPasswordDBConfig(BaseModel):
    class Config:
        use_union = True
    url: str
    query: str
    username: str
    password: str
    hash_type: str
    salt: str
    entropy: int
    hashtype: str
    source: str
