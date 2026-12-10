"""Delta update service — binary diff patch generation and application.

Attempts to use bsdiff4 for best compression. Falls back to zlib-compressed
raw binary if bsdiff4 is not installed.

Delta patches are stored in the DB as base64-encoded blobs alongside the
target AppVersion record (in metadata_json["delta_patch"]).

Commands: UPDATE.DELTA.CREATE, UPDATE.DELTA.APPLY, UPDATE.DELTA.LIST
"""

import base64
import hashlib
import logging
import zlib

logger = logging.getLogger("bastion.delta_updates")

try:
    import bsdiff4
    _BSDIFF_AVAILABLE = True
    logger.info("delta_updates: using bsdiff4")
except ImportError:
    bsdiff4 = None
    _BSDIFF_AVAILABLE = False
    logger.warning("delta_updates: bsdiff4 not installed, using zlib fallback")

ALGO_BSDIFF = "bsdiff4"
ALGO_ZLIB = "zlib"


def create_delta(source: bytes, target: bytes) -> dict:
    """Generate a binary delta from source to target.

    Returns:
        {
            "algorithm": "bsdiff4" | "zlib",
            "patch_b64": "<base64>",
            "patch_size": N,
            "source_sha256": "...",
            "target_sha256": "...",
            "target_size": N,
            "compression_ratio": 0.xx,
        }
    """
    src_sha = hashlib.sha256(source).hexdigest()
    tgt_sha = hashlib.sha256(target).hexdigest()

    if _BSDIFF_AVAILABLE:
        patch_bytes = bsdiff4.diff(source, target)
        algo = ALGO_BSDIFF
    else:
        # Fallback: store compressed target (not a true delta, but functional)
        patch_bytes = zlib.compress(target, level=9)
        algo = ALGO_ZLIB

    patch_b64 = base64.b64encode(patch_bytes).decode()
    ratio = round(len(patch_bytes) / max(len(target), 1), 4)

    logger.info(
        "delta.created algo=%s src_sha=%s tgt_sha=%s patch_size=%d ratio=%.3f",
        algo, src_sha[:8], tgt_sha[:8], len(patch_bytes), ratio,
    )

    return {
        "algorithm": algo,
        "patch_b64": patch_b64,
        "patch_size": len(patch_bytes),
        "source_sha256": src_sha,
        "target_sha256": tgt_sha,
        "target_size": len(target),
        "compression_ratio": ratio,
    }


def apply_delta(source: bytes, patch_b64: str, algorithm: str) -> bytes:
    """Apply a binary delta patch to produce the target.

    Args:
        source: Original file bytes.
        patch_b64: Base64-encoded patch produced by create_delta().
        algorithm: "bsdiff4" or "zlib".

    Returns:
        Reconstructed target bytes.
    """
    patch_bytes = base64.b64decode(patch_b64)

    if algorithm == ALGO_BSDIFF:
        if not _BSDIFF_AVAILABLE:
            raise RuntimeError("bsdiff4 not installed — cannot apply bsdiff4 patch")
        return bsdiff4.patch(source, patch_bytes)

    if algorithm == ALGO_ZLIB:
        return zlib.decompress(patch_bytes)

    raise ValueError(f"Unknown delta algorithm: {algorithm!r}")


def verify_delta(
    target: bytes,
    patch_result: dict,
) -> bool:
    """Verify reconstructed target matches the original target checksum."""
    return hashlib.sha256(target).hexdigest() == patch_result["target_sha256"]


async def store_delta_in_version(
    db,
    *,
    version_id: str,
    from_version: str,
    patch_info: dict,
) -> None:
    """Persist delta patch metadata into AppVersion.metadata_json."""
    from sqlalchemy import select
    from models.app_version import AppVersion

    result = await db.execute(select(AppVersion).where(AppVersion.id == version_id))
    version = result.scalar_one_or_none()
    if not version:
        from utils.errors import NotFoundError
        raise NotFoundError("AppVersion", version_id)

    meta = version.metadata_json or {}
    deltas = meta.get("deltas", {})
    deltas[from_version] = {
        "algorithm": patch_info["algorithm"],
        "patch_b64": patch_info["patch_b64"],
        "patch_size": patch_info["patch_size"],
        "source_sha256": patch_info["source_sha256"],
        "target_sha256": patch_info["target_sha256"],
        "target_size": patch_info["target_size"],
        "compression_ratio": patch_info["compression_ratio"],
    }
    meta["deltas"] = deltas
    version.metadata_json = meta
    logger.info("delta.stored version_id=%s from=%s", version_id, from_version)


async def get_delta_for_version(
    db,
    *,
    version_id: str,
    from_version: str,
) -> dict | None:
    """Retrieve stored delta patch for a version upgrade path."""
    from sqlalchemy import select
    from models.app_version import AppVersion

    result = await db.execute(select(AppVersion).where(AppVersion.id == version_id))
    version = result.scalar_one_or_none()
    if not version:
        return None

    meta = version.metadata_json or {}
    return meta.get("deltas", {}).get(from_version)
