# In [session_geographic](https://github.com/bastionary/session_geographic)
# Import stdlib
from typing import Dict, Optional
# Import third-party
import pydantic
# Define BaseModel for geographic request
class GeoRequest(pydantic.BaseModel):
    # Type definitions
    location_id: Optional[str]
    location_type: Optional[str]
    # Attributes
    coordinates: Dict[str, float]
    # Constraints
    location_type = str
    location_type = str
    location_id = str
# Define BaseModel for GeographicResponse
class GeoResponse(pydantic.BaseModel):
    # Type definitions
    location: Dict[str, float]
    # Attributes
    location_id: str
    location_type: str
    # Constraints
    location_id = str
    location_type = str
# Define BaseModel for LocationConfig
class LocationConfig(pydantic.BaseModel):
    # Type definitions
    api_key: str
    # Attributes
    provider: str
    # Constraints
    api_key = str
    provider = str
# Define BaseModel for GeoConfig
class GeoConfig(pydantic.BaseModel):
    # Type definitions
    location_config: LocationConfig
    # Attributes
    max_results: int
    # Constraints
    max_results = int
