"""In-app feedback commands: FEEDBACK.SUBMIT (public, called by apps) and FEEDBACK.LIST (admin)."""
from __future__ import annotations

from middleware.command_rate_limiter import register_command_limit
from pydantic import AliasChoices, BaseModel, Field
from services import feedback

from commands.registry import registry


class FeedbackSubmitParams(BaseModel):
    """Unknown keys are dropped (pydantic's default), so an older app never breaks."""

    product_slug: str = Field(min_length=1, max_length=128)
    kind: str = Field(min_length=1, max_length=16)
    message: str = Field("", max_length=8000)
    app_version: str | None = Field(None, max_length=64)
    rating: int | None = None
    contact_email: str | None = Field(None, max_length=320)
    # Older apps send the key as license_key.
    product_key: str | None = Field(None, max_length=128,
                                    validation_alias=AliasChoices("product_key", "license_key"))


class FeedbackListParams(BaseModel):
    product_slug: str | None = Field(None, max_length=128)
    kind: str | None = Field(None, max_length=16)
    limit: int = Field(50, ge=1, le=200)
    offset: int = Field(0, ge=0)


async def feedback_submit(db, user, client_ip=None, **params):
    return await feedback.submit_feedback(db, client_ip=client_ip, **params)


async def feedback_list(db, user, **params):
    return await feedback.list_feedback(db, **params)


registry.register("FEEDBACK.SUBMIT", feedback_submit, FeedbackSubmitParams, auth_required=False,
                  inject_client_ip=True, description="Send a survey answer or issue report (called by apps)",
                  category="FEEDBACK")
registry.register("FEEDBACK.LIST", feedback_list, FeedbackListParams, auth_required=True,
                  permissions=["sys.admin"], description="List feedback (admin)", category="FEEDBACK")

# Per caller (IP when anonymous). Generous enough for a person, tight for a script.
register_command_limit("FEEDBACK.SUBMIT", 10, 3600)
