"""
from pydantic import BaseModels

class FeatureFlagRequest(BaseModel):
    type: str
    feature_name: str
    variant: str
    context: dict

class FeatureFlagResponse(BaseModel):
    type: str
    feature_name: str
    variant: str
    context: dict

class FeatureFlagConfig(BaseModel):
    flags: list[FeatureFlagRequest]
    version: str
    updated_at: str
"""
