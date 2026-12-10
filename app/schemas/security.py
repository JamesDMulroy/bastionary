from pydantic import BaseModel


class HIBPCheckParams(BaseModel):
    password: str


class GeoValidateParams(BaseModel):
    session_ip: str
    expected_location: str | None = None
    trusted_locations: list[str] = []
