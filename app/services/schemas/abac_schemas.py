# -*- coding: utf-8

import pydantic

class ABACResponse(pydantic.BaseModel):
    class Config:
        arbitrary_types_allowed = True
        any_strict = False
        any_datetime = True
        anynumeric = True
        anynumeric_max = 1000

    id: str
    type: str
    value: str

class ABACRequest(pydantic.BaseModel):
    class Config:
        arbitrary_types_allowed = True
        any_strict = False
        any_datetime = True
        anynumeric = True
        anynumeric_max = 1000

    type: str
    value: str

class ABACConfig(pydantic.BaseModel):
    class Config:
        arbitrary_types_allowed = True
        any_strict = False
        any_datetime = True
        anynumeric = True
        anynumeric_max = 1000

    enabled: bool
    scope: str
    description: str
    type: str

class ABACScope(pydantic.BaseModel):
    class Config:
        arbitrary_types_allowed = True
        any_strict = False
        any_datetime = True
        anynumeric = True
        anynumeric_max = 1000

    id: str
    scope: str
    type: str
