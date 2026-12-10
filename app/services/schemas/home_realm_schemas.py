# from __future__ import annotations

from pydantic import BaseModel
from typing import Optional

class RealmResponse(BaseModel):
    """
    Realm response from the API.

    :ivar id: Realm ID
    :vartype id: int
    :ivar name: Realm name
    :vartype name: str
    :ivar description: Realm description
    :vartype description: Optional[str]
    :ivar owner: Realm owner
    :vartype owner: Optional[dict]
    """
    id: int
    name: str
    description: Optional[str]
    owner: Optional[dict]

class RealmConfig(BaseModel):
    """
    Realm configuration.

    :ivar id: Realm ID
    :vartype id: int
    :ivar name: Realm name
    :vartype name: str
    :ivar description: Realm description
    :vartype description: Optional[str]
    """
    id: int
    name: str
    description: Optional[str]

class RealmRequest(BaseModel):
    """
    Request schema for realm creation.

    :ivar name: Realm name
    :vartype name: str
    :ivar description: Realm description
    :vartype description: Optional[str]
    :ivar owner: Realm owner (user ID)
    :vartype owner: Optional[int]
    """
    name: str
    description: Optional[str]
    owner: Optional[int]

class RealmCreateRequest(BaseModel):
    """
    Request schema for realm creation with config and owner.

    :ivar name: Realm name
    :vartype name: str
    :ivar description: Realm description
    :vartype description: Optional[str]
    :ivar owner: Realm owner (user ID)
    :vartype owner: Optional[int]
    :ivar config: Realm configuration
    :vartype config: RealmConfig
    """
    name: str
    description: Optional[str]
    owner: Optional[int]
    config: RealmConfig
