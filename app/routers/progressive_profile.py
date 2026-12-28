"""Progressive profile routes — step-by-step profile completion with per-user DB persistence.

Steps are stored in user.metadata_json['progressive_profile'] so they survive restarts
and are scoped to each individual user (not shared global state).
"""

from __future__ import annotations

from datetime import UTC, datetime

from database import get_db
from fastapi import APIRouter, Depends
from middleware.auth import require_user
from models.user import User
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from utils.errors import BastionError, NotFoundError, error_response, internal_message, success_response

router = APIRouter(prefix="/progressive-profile", tags=["profile"])

_META_KEY = "progressive_profile"

# Canonical step definitions — order matters; step_id is the list index + 1.
# `title`/`description` are the human-readable labels the hosted /onboarding UI renders
# (it falls back to the bare step_id number when title is absent — NXT-42(c)).
_STEP_DEFINITIONS = [
    {"step_id": 1, "step_name": "full_name",       "required": True,
     "title": "Add your full name",        "description": "Tell us who you are."},
    {"step_id": 2, "step_name": "job_title",        "required": True,
     "title": "Add your job title",        "description": "What is your role?"},
    {"step_id": 3, "step_name": "company",          "required": True,
     "title": "Add your company",          "description": "Where do you work?"},
    {"step_id": 4, "step_name": "timezone",         "required": True,
     "title": "Set your timezone",         "description": "So times display correctly for you."},
    {"step_id": 5, "step_name": "profile_picture",  "required": False,
     "title": "Upload a profile picture",  "description": "Optional — add a photo to your profile."},
]


class CompleteStepRequest(BaseModel):
    value: str | None = Field(None, max_length=512)


class ProfilePictureRequest(BaseModel):
    image_url: str = Field(..., min_length=5, max_length=2048)


def _now_iso() -> str:
    return datetime.now(UTC).replace(tzinfo=None).isoformat()


def _get_steps(user: User) -> list[dict]:
    """Return the user's profile steps, merging saved state into the canonical definitions."""
    meta: dict = user.metadata_json or {}
    saved: dict = meta.get(_META_KEY, {})
    completed: dict = saved.get("steps", {})  # step_name -> {completed, value, updated_at}

    steps = []
    for defn in _STEP_DEFINITIONS:
        state = completed.get(defn["step_name"], {})
        steps.append({
            **defn,
            "completed": state.get("completed", False),
            "value": state.get("value"),
            "updated_at": state.get("updated_at"),
        })
    return steps


def _save_step(user: User, step_name: str, value: str | None) -> None:
    """Persist a completed step into user.metadata_json."""
    meta: dict = user.metadata_json or {}
    profile: dict = meta.setdefault(_META_KEY, {})
    profile.setdefault("steps", {})[step_name] = {
        "completed": True,
        "value": value,
        "updated_at": _now_iso(),
    }
    user.metadata_json = meta


def _progress(steps: list[dict]) -> dict:
    total = len(steps)
    completed = sum(1 for s in steps if s["completed"])
    remaining_required = sum(1 for s in steps if s["required"] and not s["completed"])
    next_step = next((s["step_id"] for s in steps if not s["completed"]), None)
    return {
        "total_steps": total,
        "completed_steps": completed,
        "percent_complete": round((completed / total) * 100 if total else 100.0, 2),
        "remaining_required_steps": remaining_required,
        "next_step_id": next_step,
    }


@router.get("/steps")
async def get_profile_steps(
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Return all profile steps and their completion state for the current user."""
    steps = _get_steps(user)
    return success_response("PROFILE.GET_STEPS", {"steps": steps})


@router.get("/next-step")
async def get_next_step(
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Return the next incomplete profile step for the current user."""
    steps = _get_steps(user)
    step = next((s for s in steps if not s["completed"]), None)
    if step is None:
        return success_response("PROFILE.NEXT_STEP", {"next_step": None, "complete": True})
    return success_response("PROFILE.NEXT_STEP", {"next_step": step, "complete": False})


@router.post("/complete-step/{step_id}")
async def complete_step(
    step_id: int,
    body: CompleteStepRequest,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Mark a profile step as complete and save its value for the current user."""
    try:
        defn = next((d for d in _STEP_DEFINITIONS if d["step_id"] == step_id), None)
        if defn is None:
            raise NotFoundError("ProfileStep", str(step_id))

        _save_step(user, defn["step_name"], body.value)
        await db.flush()
        await db.commit()

        steps = _get_steps(user)
        step_state = next(s for s in steps if s["step_id"] == step_id)
        return success_response("PROFILE.COMPLETE_STEP", {
            "step": step_state,
            "progress": _progress(steps),
        })
    except BastionError as e:
        return error_response("PROFILE.COMPLETE_STEP", e.code, e.message)
    except Exception as e:
        return error_response("PROFILE.COMPLETE_STEP", "INTERNAL_ERROR", internal_message("PROFILE.COMPLETE_STEP", e))


@router.post("/profile-picture")
async def set_profile_picture(
    body: ProfilePictureRequest,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Set the profile picture URL and mark that step complete. Also updates user.avatar_url."""
    try:
        _save_step(user, "profile_picture", body.image_url)
        user.avatar_url = body.image_url
        await db.flush()
        await db.commit()
        return success_response("PROFILE.SET_PICTURE", {
            "image_url": body.image_url,
            "avatar_url": user.avatar_url,
        })
    except BastionError as e:
        return error_response("PROFILE.SET_PICTURE", e.code, e.message)
    except Exception as e:
        return error_response("PROFILE.SET_PICTURE", "INTERNAL_ERROR", internal_message("PROFILE.SET_PICTURE", e))


@router.get("/profile-picture")
async def get_profile_picture(
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Return the current user's profile picture URL."""
    return success_response("PROFILE.GET_PICTURE", {"image_url": user.avatar_url})


@router.get("/completeness")
async def get_completeness(
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Return profile completeness score and step breakdown for the current user."""
    steps = _get_steps(user)
    return success_response("PROFILE.COMPLETENESS", {
        "progress": _progress(steps),
        "steps": steps,
    })
