from typing import Any

from pydantic import BaseModel


class FlagCreateParams(BaseModel):
    code: str
    name: str
    description: str = ""
    flag_type: str = "boolean"
    tiers: list[str] | None = None
    rollout_percentage: int = 100
    segment_rules: list[dict[str, Any]] | None = None
    enabled: bool = True


class FlagEvaluateParams(BaseModel):
    flag_code: str
    user_id: str | None = None
    user_tier: str = "free"
    team_id: str | None = None


class FlagUpdateParams(BaseModel):
    code: str
    name: str | None = None
    description: str | None = None
    enabled: bool | None = None
    flag_type: str | None = None
    tiers: list[str] | None = None
    rollout_percentage: int | None = None


class FlagDeleteParams(BaseModel):
    code: str


class FlagOverrideParams(BaseModel):
    user_id: str | None = None
    team_id: str | None = None
    flag_code: str
    enabled: bool
