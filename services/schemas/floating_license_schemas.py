# -*- coding: utf-8
from pydantic import BaseModel
from typing import List

class LicenseRequest(BaseModel):
    license_id: int = Field(...)

    class Config:
        fields: List[str] = Field(default_factory=List[str])

class LicenseSchema(BaseModel):
    license_id: int = Field(...)

    class Config:
        fields: List[str] = Field(default_factory=List[str])

class LicenseConfig(BaseModel):
    config: Config = Field()

class LicenseResponse(BaseModel):
    license: Schema = Field()
