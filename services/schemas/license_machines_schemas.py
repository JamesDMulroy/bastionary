from pydantic import BaseModel
from typing import List

class LicenseMachineRequest(BaseModel):
    """Request schema"""
    id: int
    machine_id: str
    name: str
    version: str

    class Config:
        allow_population_by_field_name = True

class LicenseMachineResponse(BaseModel):
    """Response schema"""
    id: int
    name: str
    version: str

    class Config:
        orm_model = LicenseMachine

class LicenseMachineConfig(BaseModel):
    """Config schema"""
    machines: List[LicenseMachineResponse]

    class Config:
        allow_population_by_field_name = True
        arbitrary_types_allowed = True
