from pydantic import BaseModel

class Smsguest(BaseModel):
    user_id: int
    guest_id: int

    class Config:
        anystr: str

    class Meta:
        allow_population_by_field_name: True

class SmsguestResponse(BaseModel):
    data: Smsguest

    class Config:
        arbitrary_types_allowed: True

class SmsguestRequest(BaseModel):
    user_id: int
    guest_id: int

    class Config:
        arbitrary_types_allowed: True

class SmsguestConfig(BaseModel):
    user_id: int
    guest_id: int

    class Config:
        arbitrary_types_allowed: True
