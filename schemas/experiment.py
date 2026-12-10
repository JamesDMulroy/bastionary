from pydantic import BaseModel, Field


class ExperimentCreateParams(BaseModel):
    name: str
    flag_code: str
    variants: list[dict]
    traffic_percentage: int = Field(default=100, ge=0, le=100)
    start_at: str | None = None
    end_at: str | None = None
    allocation_mode: str = "fixed"
    significance_level: float = Field(default=0.05, gt=0.0, lt=1.0)


class ExperimentAssignParams(BaseModel):
    name: str
    user_id: str | None = None


class ExperimentTrackParams(BaseModel):
    experiment_name: str
    user_id: str | None = None
    event_name: str
    value: float = 1.0


class ExperimentResultsParams(BaseModel):
    name: str


class ExperimentDeleteParams(BaseModel):
    name: str
