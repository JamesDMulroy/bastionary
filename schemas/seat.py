from pydantic import BaseModel


class SeatUsageParams(BaseModel):
    team_id: str
    app_id: str


class SeatUpdateParams(BaseModel):
    license_id: str
    new_max_seats: int
