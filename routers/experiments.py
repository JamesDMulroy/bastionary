"""A/B testing / experiment routes."""

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from database import get_db
from middleware.auth import require_user as require_auth
from utils.errors import BastionError, error_response, success_response
import services.ab_testing as ab_svc

router = APIRouter(prefix="/experiments", tags=["experiments", "feature-flags"])


class CreateExperiment(BaseModel):
    name: str
    flag_code: str
    variants: list[dict]
    traffic_percentage: int = 100
    start_at: str | None = None
    end_at: str | None = None
    allocation_mode: str = "fixed"
    significance_level: float = 0.05


class TrackEvent(BaseModel):
    experiment_name: str
    event_name: str
    value: float = 1.0


@router.post("/")
async def create_experiment(
    body: CreateExperiment,
    db=Depends(get_db),
    user=Depends(require_auth),
):
    """Create a new A/B test experiment."""
    try:
        result = await ab_svc.create_experiment(
            db,
            body.name,
            body.flag_code,
            body.variants,
            body.traffic_percentage,
            body.start_at,
            body.end_at,
            body.allocation_mode,
            body.significance_level,
        )
        return success_response("EXPERIMENT.CREATE", result)
    except BastionError as e:
        return error_response("EXPERIMENT.CREATE", e.code, e.message)


@router.get("/")
async def list_experiments(
    db=Depends(get_db),
    user=Depends(require_auth),
):
    """List all active experiments."""
    return success_response("EXPERIMENT.LIST", {"experiments": await ab_svc.list_experiments(db)})


@router.get("/{name}/assign")
async def assign_variant(
    name: str,
    db=Depends(get_db),
    user=Depends(require_auth),
):
    """Get the variant assignment for the current user in an experiment."""
    try:
        result = await ab_svc.assign_variant(db, name, str(user.id))
        return success_response("EXPERIMENT.ASSIGN", result)
    except BastionError as e:
        return error_response("EXPERIMENT.ASSIGN", e.code, e.message)


@router.post("/track")
async def track_event(
    body: TrackEvent,
    db=Depends(get_db),
    user=Depends(require_auth),
):
    """Track a conversion event for the current user in an experiment."""
    try:
        result = await ab_svc.track_event(db, body.experiment_name, str(user.id), body.event_name, body.value)
        return success_response("EXPERIMENT.TRACK", result)
    except BastionError as e:
        return error_response("EXPERIMENT.TRACK", e.code, e.message)


@router.get("/{name}/results")
async def get_experiment_results(
    name: str,
    db=Depends(get_db),
    user=Depends(require_auth),
):
    """Get current results for an experiment."""
    try:
        result = await ab_svc.get_experiment_results(db, name)
        return success_response("EXPERIMENT.RESULTS", result)
    except BastionError as e:
        return error_response("EXPERIMENT.RESULTS", e.code, e.message)


@router.delete("/{name}")
async def delete_experiment(
    name: str,
    db=Depends(get_db),
    user=Depends(require_auth),
):
    """Delete an experiment and all its data."""
    try:
        result = await ab_svc.delete_experiment(db, name)
        return success_response("EXPERIMENT.DELETE", result)
    except BastionError as e:
        return error_response("EXPERIMENT.DELETE", e.code, e.message)
