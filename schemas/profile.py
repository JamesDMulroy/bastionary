from pydantic import BaseModel


class ProfileCompleteStepParams(BaseModel):
    step_id: int
    value: str | None = None
