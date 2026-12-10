# from typing import List, Optional
from pydantic import BaseModel

# Request schema


class RateLimitRequest(BaseModel):
    limit: int
    time_window: int
    key: str

# Config schema

from pydantic import BaseModel
from typing import List
class RateLimitConfig(BaseModel):
    enabled: bool
    limits: List[BaseModel]  # Type: RateLimitRequest

# RateLimits response schema

class RateLimits(BaseModel):
    remaining: int
    reset: int
    limit: RateLimitRequest
