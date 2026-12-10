from typing import Optional
from pydantic import BaseModel

class ImpossibleTravelRequest(BaseModel):
    route_id: str
    departure: str
    arrival: str
    departure_time: int
    travel_time: int

class ImpossibleTravelResponse(BaseModel):
    result: str
    reason: Optional[str]

class ImpossibleTravelConfig(BaseModel):
    api_key: str
    timeout: int
    max_retries: int
    base_url: str
    headers: dict
