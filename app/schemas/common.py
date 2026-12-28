from typing import Any

from pydantic import BaseModel, Field


class CommandRequest(BaseModel):
    command: str
    params: dict[str, Any] = {}


class CommandResponse(BaseModel):
    ok: bool
    command: str
    data: Any = None
    error: dict[str, str] | None = None


class PaginationParams(BaseModel):
    page: int = Field(1, ge=1)
    per_page: int = Field(50, ge=1, le=200)
    sort_by: str = "created_at"
    sort_dir: str = "desc"
