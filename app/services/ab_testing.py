"""Persistent A/B testing framework with scheduling, stats, and bandits."""

import hashlib
import math
import random
from datetime import datetime, timezone

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from models.experiment import ExperimentAssignment, ExperimentEvent, ExperimentModel
from utils.errors import NotFoundError, ValidationError


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _parse_iso(value: str | None) -> datetime | None:
    if not value:
        return None
    return datetime.fromisoformat(value.replace("Z", "+00:00")).replace(tzinfo=None)


def _experiment_status(exp: ExperimentModel) -> str:
    now = _utcnow()
    if exp.start_at and now < exp.start_at:
        return "scheduled"
    if exp.end_at and now > exp.end_at:
        return "completed"
    return "running"


def _is_active(exp: ExperimentModel) -> bool:
    return _experiment_status(exp) == "running"


def _serialize_experiment(exp: ExperimentModel) -> dict:
    return {
        "name": exp.name,
        "flag_code": exp.flag_code,
        "variants": exp.variants or [],
        "traffic_percentage": exp.traffic_percentage,
        "allocation_mode": exp.allocation_mode,
        "significance_level": exp.significance_level,
        "status": _experiment_status(exp),
        "start_at": exp.start_at.isoformat() if exp.start_at else None,
        "end_at": exp.end_at.isoformat() if exp.end_at else None,
        "created_at": exp.created_at.isoformat() if exp.created_at else None,
        "updated_at": exp.updated_at.isoformat() if exp.updated_at else None,
    }


async def _get_experiment(db: AsyncSession, name: str) -> ExperimentModel:
    result = await db.execute(select(ExperimentModel).where(ExperimentModel.name == name))
    exp = result.scalar_one_or_none()
    if not exp:
        raise NotFoundError("Experiment", name)
    return exp


def _validate_variants(variants: list[dict]) -> None:
    if len(variants) < 2:
        raise ValidationError("at least two variants are required")
    total_weight = sum(int(v.get("weight", 0)) for v in variants)
    if total_weight != 100:
        raise ValidationError(f"variant weights must sum to 100 (got {total_weight})")
    seen = set()
    for variant in variants:
        name = (variant.get("name") or "").strip()
        if not name:
            raise ValidationError("each variant requires a name")
        if name in seen:
            raise ValidationError(f"duplicate variant name: {name}")
        seen.add(name)


async def create_experiment(
    db: AsyncSession,
    name: str,
    flag_code: str,
    variants: list[dict],
    traffic_percentage: int = 100,
    start_at: str | None = None,
    end_at: str | None = None,
    allocation_mode: str = "fixed",
    significance_level: float = 0.05,
) -> dict:
    _validate_variants(variants)
    if allocation_mode not in {"fixed", "bandit"}:
        raise ValidationError("allocation_mode must be 'fixed' or 'bandit'")
    if not 0 <= traffic_percentage <= 100:
        raise ValidationError("traffic_percentage must be between 0 and 100")
    if not 0 < significance_level < 1:
        raise ValidationError("significance_level must be between 0 and 1")

    parsed_start = _parse_iso(start_at)
    parsed_end = _parse_iso(end_at)
    if parsed_start and parsed_end and parsed_end <= parsed_start:
        raise ValidationError("end_at must be after start_at")

    existing = await db.execute(select(ExperimentModel).where(ExperimentModel.name == name))
    if existing.scalar_one_or_none():
        raise ValidationError(f"Experiment '{name}' already exists")

    exp = ExperimentModel(
        name=name,
        flag_code=flag_code,
        variants=variants,
        traffic_percentage=traffic_percentage,
        allocation_mode=allocation_mode,
        significance_level=significance_level,
        start_at=parsed_start,
        end_at=parsed_end,
    )
    db.add(exp)
    await db.flush()
    return _serialize_experiment(exp)


async def list_experiments(db: AsyncSession) -> list[dict]:
    result = await db.execute(select(ExperimentModel).order_by(ExperimentModel.created_at.desc()))
    experiments = result.scalars().all()
    items = []
    for exp in experiments:
        participants = (
            await db.execute(
                select(func.count(ExperimentAssignment.id)).where(
                    ExperimentAssignment.experiment_name == exp.name
                )
            )
        ).scalar() or 0
        row = _serialize_experiment(exp)
        row["participants"] = participants
        items.append(row)
    return items


async def _get_assignment_stats(db: AsyncSession, experiment_name: str) -> dict[str, int]:
    assignment_rows = (
        await db.execute(
            select(
                ExperimentAssignment.variant_name,
                func.count(ExperimentAssignment.id),
            )
            .where(ExperimentAssignment.experiment_name == experiment_name)
            .group_by(ExperimentAssignment.variant_name)
        )
    ).all()
    return {variant: count for variant, count in assignment_rows}


async def _get_conversion_stats(db: AsyncSession, experiment_name: str) -> dict[str, int]:
    conversion_rows = (
        await db.execute(
            select(
                ExperimentEvent.variant_name,
                func.count(func.distinct(ExperimentEvent.user_id)),
            )
            .where(
                ExperimentEvent.experiment_name == experiment_name,
                ExperimentEvent.event_name == "conversion",
            )
            .group_by(ExperimentEvent.variant_name)
        )
    ).all()
    return {variant: count for variant, count in conversion_rows}


def _seeded_random(experiment_name: str, user_id: str) -> random.Random:
    seed = int(hashlib.sha256(f"{experiment_name}:{user_id}".encode()).hexdigest(), 16)
    return random.Random(seed)


async def _choose_bandit_variant(db: AsyncSession, exp: ExperimentModel, user_id: str) -> str:
    assignment_counts = await _get_assignment_stats(db, exp.name)
    conversion_counts = await _get_conversion_stats(db, exp.name)
    rng = _seeded_random(exp.name, user_id)
    best_variant = exp.variants[0]["name"]
    best_score = -1.0
    for variant in exp.variants:
        name = variant["name"]
        successes = conversion_counts.get(name, 0)
        trials = assignment_counts.get(name, 0)
        failures = max(trials - successes, 0)
        score = rng.betavariate(successes + 1, failures + 1)
        if score > best_score:
            best_score = score
            best_variant = name
    return best_variant


def _bucket_user(experiment_name: str, user_id: str) -> int:
    h = hashlib.sha256(f"{experiment_name}:{user_id}".encode()).hexdigest()
    return int(h[:8], 16) % 100


async def assign_variant(db: AsyncSession, experiment_name: str, user_id: str) -> dict:
    exp = await _get_experiment(db, experiment_name)
    if not _is_active(exp):
        return {
            "experiment": experiment_name,
            "variant": None,
            "in_traffic": False,
            "reason": f"Experiment is {_experiment_status(exp)}",
        }

    existing = await db.execute(
        select(ExperimentAssignment).where(
            ExperimentAssignment.experiment_name == experiment_name,
            ExperimentAssignment.user_id == str(user_id),
        )
    )
    assignment = existing.scalar_one_or_none()
    if assignment:
        return {
            "experiment": experiment_name,
            "variant": assignment.variant_name,
            "assigned": True,
            "in_traffic": True,
        }

    if _bucket_user(experiment_name, str(user_id)) >= exp.traffic_percentage:
        return {"experiment": experiment_name, "variant": None, "in_traffic": False}

    if exp.allocation_mode == "bandit":
        variant_name = await _choose_bandit_variant(db, exp, str(user_id))
    else:
        bucket = _bucket_user(f"{experiment_name}:variant", str(user_id))
        cumulative = 0
        variant_name = exp.variants[-1]["name"]
        for variant in exp.variants:
            cumulative += int(variant.get("weight", 0))
            if bucket < cumulative:
                variant_name = variant["name"]
                break

    assignment = ExperimentAssignment(
        experiment_name=experiment_name,
        user_id=str(user_id),
        variant_name=variant_name,
    )
    db.add(assignment)
    await db.flush()
    return {
        "experiment": experiment_name,
        "variant": variant_name,
        "assigned": True,
        "in_traffic": True,
        "allocation_mode": exp.allocation_mode,
    }


async def track_event(
    db: AsyncSession, experiment_name: str, user_id: str, event_name: str, value: float = 1.0
) -> dict:
    await _get_experiment(db, experiment_name)
    assignment = (
        await db.execute(
            select(ExperimentAssignment).where(
                ExperimentAssignment.experiment_name == experiment_name,
                ExperimentAssignment.user_id == str(user_id),
            )
        )
    ).scalar_one_or_none()
    if not assignment:
        return {"tracked": False, "reason": "User not assigned to experiment"}
    event = ExperimentEvent(
        experiment_name=experiment_name,
        user_id=str(user_id),
        variant_name=assignment.variant_name,
        event_name=event_name,
        value=float(value),
    )
    db.add(event)
    await db.flush()
    return {
        "tracked": True,
        "experiment": experiment_name,
        "variant": assignment.variant_name,
        "event": event_name,
    }


def _z_score(p1: float, p2: float, n1: int, n2: int) -> float | None:
    if n1 <= 0 or n2 <= 0:
        return None
    pooled = ((p1 * n1) + (p2 * n2)) / (n1 + n2)
    variance = pooled * (1 - pooled) * ((1 / n1) + (1 / n2))
    if variance <= 0:
        return None
    return (p2 - p1) / math.sqrt(variance)


def _normal_cdf(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def _confidence_interval(rate: float, n: int, z: float = 1.96) -> tuple[float, float]:
    if n <= 0:
        return (0.0, 0.0)
    margin = z * math.sqrt((rate * (1 - rate)) / n)
    return (max(0.0, rate - margin), min(1.0, rate + margin))


async def get_experiment_results(db: AsyncSession, experiment_name: str) -> dict:
    exp = await _get_experiment(db, experiment_name)
    assignment_counts = await _get_assignment_stats(db, experiment_name)
    event_rows = (
        await db.execute(
            select(
                ExperimentEvent.variant_name,
                func.count(ExperimentEvent.id),
                func.count(func.distinct(ExperimentEvent.user_id)),
                func.coalesce(func.sum(ExperimentEvent.value), 0.0),
            )
            .where(ExperimentEvent.experiment_name == experiment_name)
            .group_by(ExperimentEvent.variant_name)
        )
    ).all()
    event_map = {
        variant_name: {
            "events": total_events,
            "conversions": distinct_users,
            "total_value": float(total_value or 0.0),
        }
        for variant_name, total_events, distinct_users, total_value in event_rows
    }

    variants: dict[str, dict] = {}
    baseline_name = exp.variants[0]["name"]
    baseline_rate = 0.0
    baseline_n = max(assignment_counts.get(baseline_name, 0), 0)

    for idx, variant in enumerate(exp.variants):
        name = variant["name"]
        participants = assignment_counts.get(name, 0)
        data = event_map.get(name, {"events": 0, "conversions": 0, "total_value": 0.0})
        conversion_rate = data["conversions"] / participants if participants else 0.0
        ci_low, ci_high = _confidence_interval(conversion_rate, participants)
        row = {
            "participants": participants,
            "events": data["events"],
            "conversions": data["conversions"],
            "conversion_rate": conversion_rate,
            "conversion_ci_95": [ci_low, ci_high],
            "total_value": data["total_value"],
        }
        if idx == 0:
            baseline_rate = conversion_rate
        else:
            z = _z_score(baseline_rate, conversion_rate, baseline_n, participants)
            p_value = None if z is None else 2 * (1 - _normal_cdf(abs(z)))
            row["delta_vs_control"] = conversion_rate - baseline_rate
            row["p_value_vs_control"] = p_value
            row["significant_vs_control"] = bool(
                p_value is not None and p_value < exp.significance_level
            )
        variants[name] = row

    best_variant = max(
        variants.items(),
        key=lambda item: (item[1]["conversion_rate"], item[1]["participants"]),
    )[0] if variants else None

    return {
        **_serialize_experiment(exp),
        "total_participants": sum(assignment_counts.values()),
        "variants": variants,
        "best_variant": best_variant,
    }


async def delete_experiment(db: AsyncSession, name: str) -> dict:
    exp = await _get_experiment(db, name)
    await db.execute(delete(ExperimentAssignment).where(ExperimentAssignment.experiment_name == name))
    await db.execute(delete(ExperimentEvent).where(ExperimentEvent.experiment_name == name))
    await db.delete(exp)
    await db.flush()
    return {"deleted": True, "name": name}
