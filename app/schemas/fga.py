"""Request shapes for relation tuples, shared by the /fga routes and the FGA.* commands."""
from datetime import datetime, timezone
from typing import Annotated, Literal

from pydantic import BaseModel, Field, field_validator

Name = Annotated[str, Field(min_length=1, max_length=128)]
Ref = Annotated[str, Field(min_length=1, max_length=256)]


class TupleRef(BaseModel):
    object_type: Name
    object_id: Ref
    relation: Name
    subject_type: Name
    subject_id: Ref
    namespace: Name = "default"


class TupleCheck(TupleRef):
    pass


class TupleDelete(TupleRef):
    subject_relation: Name | None = None


class TupleWrite(TupleDelete):
    """``starts_at`` and ``expires_at`` bound when the tuple counts; either may be
    left out. A time without a zone is read as UTC."""
    starts_at: datetime | None = None
    expires_at: datetime | None = None

    @field_validator("starts_at", "expires_at")
    @classmethod
    def _naive_utc(cls, value: datetime | None) -> datetime | None:
        if value is not None and value.tzinfo is not None:
            value = value.astimezone(timezone.utc).replace(tzinfo=None)
        return value


class TupleRead(BaseModel):
    object_type: Name | None = None
    object_id: Ref | None = None
    relation: Name | None = None
    subject_type: Name | None = None
    subject_id: Ref | None = None
    namespace: Name = "default"
    limit: int = Field(100, ge=1, le=1000)
    cursor: str | None = Field(None, max_length=512)
    include_inactive: bool = False


class TupleExpand(BaseModel):
    object_type: Name
    object_id: Ref
    relation: Name
    namespace: Name = "default"
    limit: int = Field(1000, ge=1, le=1000)


class ChangesQuery(BaseModel):
    """A page of the change feed after ``since`` (a consistency token; empty
    starts from the oldest change kept)."""
    since: str | None = Field(None, max_length=128)
    namespace: Name | None = None
    entity: Literal["tuple", "model"] | None = None
    limit: int = Field(100, ge=1, le=1000)


class DecisionsQuery(BaseModel):
    """Filters for the decision log (newest first; ``before`` pages back)."""
    namespace: Name | None = None
    subject: str | None = Field(None, min_length=1, max_length=512)
    resource: str | None = Field(None, min_length=1, max_length=512)
    allowed: bool | None = None
    since: datetime | None = None
    until: datetime | None = None
    before: int | None = Field(None, ge=1)
    limit: int = Field(100, ge=1, le=500)


class DecisionsExport(BaseModel):
    """The decision log as JSONL or CEF text, oldest first."""
    format: Literal["jsonl", "cef"] = "jsonl"
    namespace: Name | None = None
    subject: str | None = Field(None, min_length=1, max_length=512)
    resource: str | None = Field(None, min_length=1, max_length=512)
    allowed: bool | None = None
    since: datetime | None = None
    until: datetime | None = None
    limit: int = Field(10000, ge=1, le=10000)
