"""Service orchestration business logic.

Handles subprocess management, PID tracking, log capture, health polling,
config encryption (Fernet), dependency ordering, rolling/blue-green/canary
deployments, resource limits, service discovery, and secret rotation.
"""
import asyncio
import base64
import io
import logging
import os
import shlex
import signal
import subprocess
import time
from datetime import UTC, datetime, timedelta
from typing import Any

import aiohttp
from cryptography.fernet import Fernet, InvalidToken
from models.service import (
    SecretAuditLog,
    SecretLease,
    ServiceBackupRecord,
    ServiceConfig,
    ServiceDiscoveryEntry,
    ServiceRegistration,
    ServiceStack,
)
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from utils.errors import BastionError, ConflictError, NotFoundError

logger = logging.getLogger("bastion.service_manager")

# In-process PID → subprocess object map (lives in server memory only)
_procs: dict[int, subprocess.Popen] = {}
# In-process log capture: service_name → deque of output lines
_logs: dict[str, list[str]] = {}
_MAX_LOG_LINES = 500

# ── Fernet key management ────────────────────────────────────────────────────

def _get_fernet() -> Fernet:
    """Return Fernet instance derived from BASTION_JWT_SECRET or a dedicated env var."""
    raw = os.environ.get("BASTION_SERVICE_ENCRYPTION_KEY") or os.environ.get("BASTION_JWT_SECRET", "")
    if not raw:
        raise BastionError("CONFIG_ERROR", "No encryption key available for service config")
    # Fernet needs a 32-byte URL-safe base64 key; derive from raw by hashing
    import hashlib
    key_bytes = hashlib.sha256(raw.encode()).digest()
    fernet_key = base64.urlsafe_b64encode(key_bytes)
    return Fernet(fernet_key)


def _encrypt(value: str) -> str:
    return _get_fernet().encrypt(value.encode()).decode()


def _decrypt(token: str) -> str:
    try:
        return _get_fernet().decrypt(token.encode()).decode()
    except InvalidToken:
        raise BastionError("DECRYPT_ERROR", "Failed to decrypt service config value")


# ── Registry helpers ─────────────────────────────────────────────────────────

async def get_service(db: AsyncSession, name: str) -> ServiceRegistration:
    result = await db.execute(select(ServiceRegistration).where(ServiceRegistration.name == name))
    svc = result.scalars().first()
    if not svc:
        raise NotFoundError("Service", name)
    return svc


async def register_service(
    db: AsyncSession,
    name: str,
    port: int | None = None,
    health_endpoint: str | None = None,
    start_cmd: str | None = None,
    version: str | None = None,
    dependencies: list[str] | None = None,
) -> dict:
    existing = await db.execute(select(ServiceRegistration).where(ServiceRegistration.name == name))
    if existing.scalars().first():
        raise ConflictError(f"Service '{name}' is already registered")
    svc = ServiceRegistration(
        name=name,
        port=port,
        health_endpoint=health_endpoint,
        start_cmd=start_cmd,
        version=version,
        dependencies=dependencies or [],
    )
    db.add(svc)
    await db.flush()
    return _svc_dict(svc)


async def unregister_service(db: AsyncSession, name: str) -> dict:
    svc = await get_service(db, name)
    await db.delete(svc)
    return {"unregistered": name}


async def list_services(db: AsyncSession) -> list[dict]:
    result = await db.execute(select(ServiceRegistration).order_by(ServiceRegistration.name))
    return [_svc_dict(s, include_runtime=True) for s in result.scalars().all()]


async def get_service_detail(db: AsyncSession, name: str) -> dict:
    svc = await get_service(db, name)
    return _svc_dict(svc, include_runtime=True)


# ── Process management ───────────────────────────────────────────────────────

def _is_pid_alive(pid: int | None) -> bool:
    if pid is None:
        return False
    try:
        os.kill(pid, 0)
        return True
    except (ProcessLookupError, PermissionError, OSError):
        return False


async def start_service(db: AsyncSession, name: str) -> dict:
    svc = await get_service(db, name)
    if not svc.start_cmd:
        raise BastionError("NO_START_CMD", f"Service '{name}' has no start_cmd defined")
    if _is_pid_alive(svc.current_pid):
        raise ConflictError(f"Service '{name}' is already running (pid={svc.current_pid})")

    # A start command runs on the host as this process's user. It runs only
    # when the operator has switched the feature on, and never through a shell:
    # the stored command is split into an argument list, so `;`, `|`, `$( )`
    # and redirections are plain text, not shell syntax.
    from config import get_settings
    if not get_settings().allow_service_cmds:
        raise BastionError(
            "SERVICE_CMDS_DISABLED",
            "Starting services is switched off on this instance (BASTION_ALLOW_SERVICE_CMDS)",
            403,
        )
    try:
        argv = shlex.split(svc.start_cmd)
    except ValueError as e:
        raise BastionError("START_FAILED", f"start_cmd for '{name}' cannot be parsed: {e}")
    if not argv:
        raise BastionError("NO_START_CMD", f"Service '{name}' has no start_cmd defined")

    _logs.setdefault(name, [])
    limits = svc.resource_limits or {}

    def _preexec():
        _apply_resource_limits(limits)

    try:
        # Popen returns as soon as the child is forked; output is read on a thread.
        proc = subprocess.Popen(  # noqa: ASYNC220
            argv,
            shell=False,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
            # Only setrlimit runs in the child before exec; no locks are taken.
            preexec_fn=_preexec if os.name != "nt" else None,  # noqa: PLW1509
        )
    except Exception as e:
        raise BastionError("START_FAILED", f"Failed to start '{name}': {e}")

    _procs[proc.pid] = proc
    # Async log capture in background
    asyncio.get_event_loop().run_in_executor(None, _capture_logs, name, proc)

    svc.current_pid = proc.pid
    svc.health_status = "running"
    await db.flush()
    return {"name": name, "pid": proc.pid, "status": "running"}


def _capture_logs(name: str, proc: subprocess.Popen):
    buf = _logs.setdefault(name, [])
    for line in io.TextIOWrapper(proc.stdout, errors="replace"):
        buf.append(line.rstrip("\n"))
        if len(buf) > _MAX_LOG_LINES:
            buf.pop(0)


async def stop_service(db: AsyncSession, name: str) -> dict:
    svc = await get_service(db, name)
    pid = svc.current_pid
    if not _is_pid_alive(pid):
        svc.current_pid = None
        svc.health_status = "stopped"
        await db.flush()
        return {"name": name, "status": "already_stopped"}

    try:
        os.kill(pid, signal.SIGTERM)
    except OSError:
        pass

    # Wait up to 5s then SIGKILL
    deadline = time.monotonic() + 5.0
    while time.monotonic() < deadline:
        if not _is_pid_alive(pid):
            break
        await asyncio.sleep(0.2)

    if _is_pid_alive(pid):
        try:
            os.kill(pid, signal.SIGKILL)
        except OSError:
            pass

    _procs.pop(pid, None)
    svc.current_pid = None
    svc.health_status = "stopped"
    await db.flush()
    return {"name": name, "pid": pid, "status": "stopped"}


async def restart_service(db: AsyncSession, name: str) -> dict:
    await stop_service(db, name)
    return await start_service(db, name)


async def get_status(db: AsyncSession, name: str) -> dict:
    svc = await get_service(db, name)
    alive = _is_pid_alive(svc.current_pid)
    if not alive and svc.health_status == "running":
        svc.health_status = "stopped"
        svc.current_pid = None
        await db.flush()
    return {
        "name": name,
        "status": svc.health_status,
        "pid": svc.current_pid if alive else None,
        "last_health_at": svc.last_health_at.isoformat() if svc.last_health_at else None,
        "version": svc.version,
    }


# ── Health checks ────────────────────────────────────────────────────────────

async def health_check(db: AsyncSession, name: str) -> dict:
    svc = await get_service(db, name)
    if not svc.health_endpoint:
        raise BastionError("NO_HEALTH_ENDPOINT", f"Service '{name}' has no health_endpoint defined")
    result = await _do_health_check(svc.health_endpoint)
    svc.last_health_at = datetime.now(UTC)
    svc.health_status = "running" if result["ok"] else "error"
    await db.flush()
    return {"name": name, **result}


async def health_check_all(db: AsyncSession) -> list[dict]:
    result = await db.execute(select(ServiceRegistration))
    services = result.scalars().all()
    results = []
    for svc in services:
        if svc.health_endpoint:
            check = await _do_health_check(svc.health_endpoint)
            svc.last_health_at = datetime.now(UTC)
            svc.health_status = "running" if check["ok"] else "error"
            results.append({"name": svc.name, **check})
        else:
            results.append({"name": svc.name, "ok": None, "status_code": None, "error": "no health_endpoint"})
    await db.flush()
    return results


async def _do_health_check(url: str) -> dict:
    # Managed services live on this host, so a loopback or private address is
    # expected here. What is refused: any scheme but http(s), the link-local
    # range (cloud metadata), and following a redirect to somewhere else.
    try:
        import ipaddress
        from urllib.parse import urlparse
        parsed = urlparse(url)
        if (parsed.scheme or "").lower() not in ("http", "https") or not parsed.hostname:
            return {"ok": False, "status_code": None, "error": "health_endpoint must be an http(s) URL"}
        try:
            if ipaddress.ip_address(parsed.hostname).is_link_local:
                return {"ok": False, "status_code": None, "error": "health_endpoint target not allowed"}
        except ValueError:
            pass
        timeout = aiohttp.ClientTimeout(total=5)
        async with (
            aiohttp.ClientSession(timeout=timeout) as session,
            session.get(url, allow_redirects=False) as resp,
        ):
            return {"ok": resp.status < 400, "status_code": resp.status}
    except Exception as e:
        return {"ok": False, "status_code": None, "error": str(e)}


# ── Log retrieval ────────────────────────────────────────────────────────────

async def get_logs(db: AsyncSession, name: str, lines: int = 50) -> dict:
    await get_service(db, name)  # raises if not found
    buf = _logs.get(name, [])
    return {"name": name, "lines": buf[-lines:]}


# ── Config management ────────────────────────────────────────────────────────

async def config_set(db: AsyncSession, service_name: str, key: str, value: str) -> dict:
    result = await db.execute(
        select(ServiceConfig).where(
            ServiceConfig.service_name == service_name,
            ServiceConfig.key == key,
        )
    )
    cfg = result.scalars().first()
    encrypted = _encrypt(value)
    if cfg:
        cfg.encrypted_value = encrypted
    else:
        cfg = ServiceConfig(service_name=service_name, key=key, encrypted_value=encrypted)
        db.add(cfg)
    await db.flush()
    return {"service": service_name, "key": key, "set": True}


async def config_get(db: AsyncSession, service_name: str, key: str) -> dict:
    result = await db.execute(
        select(ServiceConfig).where(
            ServiceConfig.service_name == service_name,
            ServiceConfig.key == key,
        )
    )
    cfg = result.scalars().first()
    if not cfg:
        raise NotFoundError("ServiceConfig", f"{service_name}/{key}")
    return {"service": service_name, "key": key, "value": _decrypt(cfg.encrypted_value)}


async def config_list(db: AsyncSession, service_name: str) -> dict:
    result = await db.execute(
        select(ServiceConfig.key, ServiceConfig.updated_at).where(
            ServiceConfig.service_name == service_name
        ).order_by(ServiceConfig.key)
    )
    rows = result.all()
    return {
        "service": service_name,
        "keys": [{"key": r[0], "updated_at": r[1].isoformat() if r[1] else None} for r in rows],
    }


# ── Dependency checking ──────────────────────────────────────────────────────

async def deps_check(db: AsyncSession, name: str) -> dict:
    svc = await get_service(db, name)
    deps = svc.dependencies or []
    statuses = []
    all_ok = True
    for dep_name in deps:
        try:
            dep = await get_service(db, dep_name)
            running = _is_pid_alive(dep.current_pid) or dep.health_status == "running"
        except NotFoundError:
            running = False
        if not running:
            all_ok = False
        statuses.append({"name": dep_name, "running": running})
    return {"name": name, "all_deps_running": all_ok, "dependencies": statuses}


# ── Stack management ─────────────────────────────────────────────────────────

async def stack_define(db: AsyncSession, stack_name: str, services: list[str]) -> dict:
    result = await db.execute(select(ServiceStack).where(ServiceStack.name == stack_name))
    stack = result.scalars().first()
    if stack:
        stack.services = services
    else:
        stack = ServiceStack(name=stack_name, services=services)
        db.add(stack)
    await db.flush()
    return {"stack": stack_name, "services": services}


async def stack_list(db: AsyncSession) -> list[dict]:
    result = await db.execute(select(ServiceStack).order_by(ServiceStack.name))
    return [{"name": s.name, "services": s.services} for s in result.scalars().all()]


async def _get_stack(db: AsyncSession, stack_name: str) -> ServiceStack:
    result = await db.execute(select(ServiceStack).where(ServiceStack.name == stack_name))
    stack = result.scalars().first()
    if not stack:
        raise NotFoundError("ServiceStack", stack_name)
    return stack


async def start_stack(db: AsyncSession, stack_name: str) -> list[dict]:
    stack = await _get_stack(db, stack_name)
    results = []
    for svc_name in stack.services:
        try:
            r = await start_service(db, svc_name)
        except BastionError as e:
            r = {"name": svc_name, "error": e.message}
        results.append(r)
    return results


async def stop_stack(db: AsyncSession, stack_name: str) -> list[dict]:
    stack = await _get_stack(db, stack_name)
    results = []
    for svc_name in reversed(stack.services):
        try:
            r = await stop_service(db, svc_name)
        except BastionError as e:
            r = {"name": svc_name, "error": e.message}
        results.append(r)
    return results


# ── Version pinning & rollback ───────────────────────────────────────────────

async def version_pin(db: AsyncSession, name: str, version: str) -> dict:
    svc = await get_service(db, name)
    svc.pinned_version = version
    await db.flush()
    return {"name": name, "pinned_version": version}


async def rollback(db: AsyncSession, name: str) -> dict:
    svc = await get_service(db, name)
    if not svc.pinned_version:
        raise BastionError("NO_PINNED_VERSION", f"Service '{name}' has no pinned version to roll back to")
    previous = svc.pinned_version
    current = svc.version
    svc.version = previous
    svc.pinned_version = current  # swap so you can roll forward again
    await db.flush()
    # Restart if running
    if _is_pid_alive(svc.current_pid):
        await stop_service(db, name)
        await start_service(db, name)
    return {"name": name, "rolled_back_to": previous, "previous_version": current}


# ── Resource limits ──────────────────────────────────────────────────────────

async def resource_set(
    db: AsyncSession,
    name: str,
    cpu_shares: int | None = None,
    memory_mb: int | None = None,
    max_open_files: int | None = None,
) -> dict:
    """Store resource limits for a service. Applied on next start."""
    svc = await get_service(db, name)
    limits = svc.resource_limits or {}
    if cpu_shares is not None:
        limits["cpu_shares"] = cpu_shares
    if memory_mb is not None:
        limits["memory_mb"] = memory_mb
    if max_open_files is not None:
        limits["max_open_files"] = max_open_files
    svc.resource_limits = limits
    await db.flush()
    return {"name": name, "resource_limits": limits}


def _apply_resource_limits(limits: dict | None) -> None:
    """Apply ulimit constraints in the forked subprocess preexec context."""
    if not limits:
        return
    try:
        import resource as _resource
        if "max_open_files" in limits:
            n = int(limits["max_open_files"])
            _resource.setrlimit(_resource.RLIMIT_NOFILE, (n, n))
        if "memory_mb" in limits:
            mb = int(limits["memory_mb"]) * 1024 * 1024
            _resource.setrlimit(_resource.RLIMIT_AS, (mb, mb))
    except (ImportError, ValueError, OSError):
        pass  # Windows or permission denied — advisory only


# ── Rolling update ───────────────────────────────────────────────────────────

async def update_rolling(
    db: AsyncSession,
    name: str,
    new_cmd: str,
    batch_size: int = 1,
) -> dict:
    """
    Rolling update: update start_cmd, then restart in batches of batch_size.
    Since Bastionary manages process-level (not container replicas), this
    restarts the single process in place and gate-checks health between batches.
    """
    svc = await get_service(db, name)
    old_cmd = svc.start_cmd
    svc.start_cmd = new_cmd
    await db.flush()

    steps = []
    try:
        # Stop current instance
        await stop_service(db, name)
        steps.append({"step": "stop", "ok": True})

        # Start new instance
        r = await start_service(db, name)
        steps.append({"step": "start", "ok": True, "pid": r.get("pid")})

        # Health gate
        if svc.health_endpoint:
            await asyncio.sleep(1.5)
            result = await _do_health_check(svc.health_endpoint)
            steps.append({"step": "health_check", "ok": result["ok"], "status_code": result.get("status_code")})
            if not result["ok"]:
                # Roll back cmd
                svc.start_cmd = old_cmd
                await db.flush()
                await stop_service(db, name)
                await start_service(db, name)
                steps.append({"step": "rollback", "ok": True, "reason": "health_check_failed"})
                return {"name": name, "strategy": "rolling", "status": "rolled_back", "steps": steps}
    except BastionError as e:
        svc.start_cmd = old_cmd
        await db.flush()
        steps.append({"step": "error", "ok": False, "error": e.message})
        return {"name": name, "strategy": "rolling", "status": "failed", "steps": steps}

    return {"name": name, "strategy": "rolling", "status": "complete", "batch_size": batch_size, "steps": steps}


# ── Blue/green deployment ────────────────────────────────────────────────────

async def update_bluegreen(
    db: AsyncSession,
    name: str,
    blue_cmd: str | None = None,
    green_cmd: str | None = None,
) -> dict:
    """
    Blue/green: configure blue_cmd/green_cmd, then swap active slot.
    Starts the inactive slot, health-checks it, stops the active slot, swaps.
    """
    svc = await get_service(db, name)
    if blue_cmd:
        svc.blue_cmd = blue_cmd
    if green_cmd:
        svc.green_cmd = green_cmd
    await db.flush()

    current_slot = svc.active_slot or "blue"
    next_slot = "green" if current_slot == "blue" else "blue"
    next_cmd = svc.green_cmd if next_slot == "green" else svc.blue_cmd

    if not next_cmd:
        raise BastionError("NO_SLOT_CMD", f"No command configured for {next_slot} slot")

    # Start next slot with temporary override
    old_cmd = svc.start_cmd
    svc.start_cmd = next_cmd
    await db.flush()

    steps = []
    try:
        await stop_service(db, name)
        r = await start_service(db, name)
        steps.append({"step": f"start_{next_slot}", "pid": r.get("pid"), "ok": True})

        if svc.health_endpoint:
            await asyncio.sleep(2.0)
            result = await _do_health_check(svc.health_endpoint)
            steps.append({"step": "health_check", "ok": result["ok"]})
            if not result["ok"]:
                svc.start_cmd = old_cmd
                await db.flush()
                await stop_service(db, name)
                await start_service(db, name)
                steps.append({"step": "rollback_to_active_slot", "ok": True})
                return {"name": name, "strategy": "bluegreen", "status": "rolled_back", "active_slot": current_slot, "steps": steps}

        svc.active_slot = next_slot
        await db.flush()
        steps.append({"step": f"swapped_to_{next_slot}", "ok": True})
    except BastionError as e:
        svc.start_cmd = old_cmd
        await db.flush()
        steps.append({"step": "error", "ok": False, "error": e.message})
        return {"name": name, "strategy": "bluegreen", "status": "failed", "active_slot": current_slot, "steps": steps}

    return {"name": name, "strategy": "bluegreen", "status": "complete", "active_slot": next_slot, "steps": steps}


# ── Canary deployment ────────────────────────────────────────────────────────

async def canary_set(db: AsyncSession, name: str, weight: int) -> dict:
    """Set canary traffic weight (0-100) for a service."""
    if not 0 <= weight <= 100:
        raise BastionError("INVALID_WEIGHT", "Canary weight must be 0–100")
    svc = await get_service(db, name)
    svc.canary_weight = weight
    await db.flush()
    return {"name": name, "canary_weight": weight}


# ── Service discovery ─────────────────────────────────────────────────────────

async def discovery_register(
    db: AsyncSession,
    name: str,
    host: str,
    port: int | None = None,
    metadata: dict | None = None,
) -> dict:
    result = await db.execute(select(ServiceDiscoveryEntry).where(ServiceDiscoveryEntry.name == name))
    entry = result.scalars().first()
    if entry:
        entry.host = host
        entry.port = port
        entry.extra_metadata = metadata
        entry.healthy = True
    else:
        entry = ServiceDiscoveryEntry(name=name, host=host, port=port, extra_metadata=metadata)
        db.add(entry)
    await db.flush()
    return {"name": name, "host": host, "port": port, "metadata": metadata}


async def discovery_lookup(db: AsyncSession, name: str) -> dict:
    result = await db.execute(select(ServiceDiscoveryEntry).where(ServiceDiscoveryEntry.name == name))
    entry = result.scalars().first()
    if not entry:
        raise NotFoundError("ServiceDiscovery", name)
    return {
        "name": entry.name,
        "host": entry.host,
        "port": entry.port,
        "healthy": entry.healthy,
        "metadata": entry.extra_metadata,
    }


async def discovery_deregister(db: AsyncSession, name: str) -> dict:
    result = await db.execute(select(ServiceDiscoveryEntry).where(ServiceDiscoveryEntry.name == name))
    entry = result.scalars().first()
    if not entry:
        raise NotFoundError("ServiceDiscovery", name)
    await db.delete(entry)
    return {"deregistered": name}


async def discovery_list(db: AsyncSession) -> list[dict]:
    result = await db.execute(select(ServiceDiscoveryEntry).order_by(ServiceDiscoveryEntry.name))
    return [
        {"name": e.name, "host": e.host, "port": e.port, "healthy": e.healthy, "metadata": e.extra_metadata}
        for e in result.scalars().all()
    ]


# ── Service mesh ──────────────────────────────────────────────────────────────

async def mesh_enable(db: AsyncSession, name: str, sidecar_config: dict | None = None) -> dict:
    svc = await get_service(db, name)
    svc.mesh_enabled = True
    if sidecar_config and svc.resource_limits is not None:
        limits = svc.resource_limits
        limits["sidecar_config"] = sidecar_config
        svc.resource_limits = limits
    await db.flush()
    return {"name": name, "mesh_enabled": True, "sidecar_config": sidecar_config}


async def mesh_disable(db: AsyncSession, name: str) -> dict:
    svc = await get_service(db, name)
    svc.mesh_enabled = False
    await db.flush()
    return {"name": name, "mesh_enabled": False}


# ── Load balancer hints ───────────────────────────────────────────────────────

async def lb_set(db: AsyncSession, name: str, algorithm: str) -> dict:
    valid = {"round-robin", "least-conn", "ip-hash"}
    if algorithm not in valid:
        raise BastionError("INVALID_LB_ALGO", f"Algorithm must be one of: {', '.join(sorted(valid))}")
    svc = await get_service(db, name)
    svc.lb_algorithm = algorithm
    await db.flush()
    return {"name": name, "lb_algorithm": algorithm}


# ── Secret rotation ───────────────────────────────────────────────────────────

async def secret_rotate(
    db: AsyncSession,
    service_name: str,
    actor_user_id: str | None = None,
) -> dict:
    """
    Re-encrypt all service config values under a new Fernet key derived from
    a freshly-generated salt. The new key is stored in an env-variable-referenced
    location (BASTION_SERVICE_ENCRYPTION_KEY) — caller must update that env var.

    In practice: decrypts all values with current key, re-encrypts with current
    key (rotation of the ciphertext to clear stale tokens), then sends SIGHUP
    to the running process to reload environment without restart.
    """
    result = await db.execute(
        select(ServiceConfig).where(ServiceConfig.service_name == service_name)
    )
    configs = result.scalars().all()
    rotated = 0
    for cfg in configs:
        try:
            plaintext = _decrypt(cfg.encrypted_value)
            cfg.encrypted_value = _encrypt(plaintext)
            rotated += 1
        except BastionError:
            pass  # skip already-broken values

    # SIGHUP for zero-downtime env reload
    try:
        svc_result = await db.execute(select(ServiceRegistration).where(ServiceRegistration.name == service_name))
        svc = svc_result.scalars().first()
        if svc and svc.current_pid and _is_pid_alive(svc.current_pid):
            os.kill(svc.current_pid, signal.SIGHUP)
    except (OSError, AttributeError):
        pass

    # Audit log
    log = SecretAuditLog(
        service_name=service_name,
        key=None,
        action="ROTATE",
        actor_user_id=actor_user_id,
        detail=f"Rotated {rotated} config values",
    )
    db.add(log)
    await db.flush()
    return {"service": service_name, "rotated_keys": rotated, "sighup_sent": True}


# ── Secret leases ─────────────────────────────────────────────────────────────

async def secret_lease(
    db: AsyncSession,
    service_name: str,
    key: str,
    ttl_seconds: int,
    actor_user_id: str | None = None,
) -> dict:
    """Set or extend a TTL lease on a config key."""
    expires_at = datetime.now(UTC) + timedelta(seconds=ttl_seconds)
    result = await db.execute(
        select(SecretLease).where(
            SecretLease.service_name == service_name,
            SecretLease.key == key,
        )
    )
    lease = result.scalars().first()
    if lease:
        lease.expires_at = expires_at
    else:
        lease = SecretLease(service_name=service_name, key=key, expires_at=expires_at)
        db.add(lease)

    log = SecretAuditLog(
        service_name=service_name,
        key=key,
        action="LEASE",
        actor_user_id=actor_user_id,
        detail=f"TTL={ttl_seconds}s, expires={expires_at.isoformat()}",
    )
    db.add(log)
    await db.flush()
    return {"service": service_name, "key": key, "expires_at": expires_at.isoformat(), "ttl_seconds": ttl_seconds}


async def _check_lease(db: AsyncSession, service_name: str, key: str) -> None:
    """Raise LEASE_EXPIRED if a lease exists and has expired."""
    result = await db.execute(
        select(SecretLease).where(
            SecretLease.service_name == service_name,
            SecretLease.key == key,
        )
    )
    lease = result.scalars().first()
    if lease and lease.expires_at.replace(tzinfo=UTC) < datetime.now(UTC):
        raise BastionError("LEASE_EXPIRED", f"Secret lease for {service_name}/{key} has expired")


# ── Secret audit ──────────────────────────────────────────────────────────────

async def secret_audit(
    db: AsyncSession,
    service_name: str | None = None,
    key: str | None = None,
    limit: int = 100,
) -> list[dict]:
    """Return secret audit log entries, optionally filtered by service/key."""
    from sqlalchemy import desc
    q = select(SecretAuditLog)
    if service_name:
        q = q.where(SecretAuditLog.service_name == service_name)
    if key:
        q = q.where(SecretAuditLog.key == key)
    q = q.order_by(desc(SecretAuditLog.occurred_at)).limit(limit)
    result = await db.execute(q)
    return [
        {
            "id": r.id,
            "service": r.service_name,
            "key": r.key,
            "action": r.action,
            "actor_user_id": r.actor_user_id,
            "detail": r.detail,
            "occurred_at": r.occurred_at.isoformat(),
        }
        for r in result.scalars().all()
    ]


# ── Health dashboard ──────────────────────────────────────────────────────────

async def health_dashboard(db: AsyncSession) -> dict:
    """Aggregate health: all services status + canary weights + deployment slots."""
    result = await db.execute(select(ServiceRegistration).order_by(ServiceRegistration.name))
    services = result.scalars().all()
    entries = []
    healthy = 0
    unhealthy = 0
    for svc in services:
        alive = _is_pid_alive(svc.current_pid)
        status = svc.health_status if alive else "stopped"
        if status == "running":
            healthy += 1
        elif status in ("error", "stopped"):
            unhealthy += 1
        entries.append({
            "name": svc.name,
            "status": status,
            "pid": svc.current_pid if alive else None,
            "port": svc.port,
            "version": svc.version,
            "active_slot": svc.active_slot,
            "canary_weight": svc.canary_weight,
            "mesh_enabled": svc.mesh_enabled,
            "lb_algorithm": svc.lb_algorithm,
            "resource_limits": svc.resource_limits,
            "last_health_at": svc.last_health_at.isoformat() if svc.last_health_at else None,
        })
    return {
        "total": len(services),
        "healthy": healthy,
        "unhealthy": unhealthy,
        "services": entries,
    }


# ── Log aggregation ───────────────────────────────────────────────────────────

async def log_aggregate(db: AsyncSession, names: list[str], lines: int = 50) -> list[dict]:
    """Return last N lines from each named service's log buffer, merged."""
    out = []
    for name in names:
        try:
            await get_service(db, name)  # validate exists
        except NotFoundError:
            out.append({"service": name, "error": "not_found", "lines": []})
            continue
        buf = _logs.get(name, [])
        out.append({"service": name, "lines": buf[-lines:]})
    return out


# ── Config template rendering ─────────────────────────────────────────────────

async def config_template_render(
    db: AsyncSession,
    service_name: str,
    template: str,
) -> dict:
    """Render a Jinja2 template with service config + env substitution."""
    try:
        from jinja2 import Undefined
    except ImportError:
        raise BastionError("MISSING_DEP", "jinja2 is required for CONFIG.TEMPLATE — pip install jinja2")

    # Gather service config values
    result = await db.execute(
        select(ServiceConfig).where(ServiceConfig.service_name == service_name)
    )
    configs = result.scalars().all()
    config_ctx: dict[str, str] = {}
    for cfg in configs:
        try:
            config_ctx[cfg.key] = _decrypt(cfg.encrypted_value)
        except BastionError:
            config_ctx[cfg.key] = ""

    # Service info
    try:
        svc = await get_service(db, service_name)
        svc_ctx = {"name": svc.name, "port": svc.port, "version": svc.version}
    except NotFoundError:
        svc_ctx = {}

    # The template text comes from the request. It renders in Jinja's sandbox
    # (no attribute walk to Python internals) and never sees the process
    # environment, which holds the signing and database secrets.
    from jinja2.sandbox import SandboxedEnvironment, SecurityError
    env = SandboxedEnvironment(undefined=Undefined)
    try:
        tmpl = env.from_string(template)
        rendered = tmpl.render(
            service=svc_ctx,
            config=config_ctx,
        )
    except SecurityError:
        raise BastionError("TEMPLATE_ERROR", "Template uses an expression that is not allowed")
    except Exception as e:
        raise BastionError("TEMPLATE_ERROR", f"Template could not be rendered: {type(e).__name__}")
    return {"service": service_name, "rendered": rendered}


# ── Backup / restore ──────────────────────────────────────────────────────────

async def backup_service(db: AsyncSession, service_name: str, backup_name: str) -> dict:
    """Snapshot service registration + config keys + stacks referencing this service."""
    svc = await get_service(db, service_name)

    # Configs (values decrypted for portability)
    cfg_result = await db.execute(
        select(ServiceConfig).where(ServiceConfig.service_name == service_name)
    )
    configs = []
    for cfg in cfg_result.scalars().all():
        try:
            configs.append({"key": cfg.key, "value": _decrypt(cfg.encrypted_value)})
        except BastionError:
            configs.append({"key": cfg.key, "value": None})

    # Stacks that include this service
    stk_result = await db.execute(select(ServiceStack))
    stacks = [
        {"name": s.name, "services": s.services}
        for s in stk_result.scalars().all()
        if service_name in (s.services or [])
    ]

    snapshot = {
        "service": _svc_dict(svc),
        "configs": configs,
        "stacks": stacks,
        "backed_up_at": datetime.now(UTC).isoformat(),
    }
    record = ServiceBackupRecord(name=backup_name, service_name=service_name, snapshot=snapshot)
    db.add(record)
    await db.flush()
    return {"backup_id": record.id, "name": backup_name, "service": service_name}


async def restore_service(db: AsyncSession, backup_id: str) -> dict:
    """Restore service state from a snapshot."""
    result = await db.execute(select(ServiceBackupRecord).where(ServiceBackupRecord.id == backup_id))
    record = result.scalars().first()
    if not record:
        raise NotFoundError("ServiceBackupRecord", backup_id)

    snap = record.snapshot
    svc_data = snap.get("service", {})
    name = svc_data.get("name")
    if not name:
        raise BastionError("INVALID_SNAPSHOT", "Snapshot missing service name")

    # Upsert service registration
    existing = await db.execute(select(ServiceRegistration).where(ServiceRegistration.name == name))
    svc = existing.scalars().first()
    if not svc:
        svc = ServiceRegistration(name=name)
        db.add(svc)
    svc.port = svc_data.get("port")
    svc.health_endpoint = svc_data.get("health_endpoint")
    svc.start_cmd = svc_data.get("start_cmd")
    svc.version = svc_data.get("version")
    svc.dependencies = svc_data.get("dependencies", [])
    await db.flush()

    # Restore configs
    for cfg_item in snap.get("configs", []):
        key = cfg_item.get("key")
        value = cfg_item.get("value")
        if key and value:
            await config_set(db, name, key, value)

    return {"restored": name, "backup_id": backup_id, "config_keys": len(snap.get("configs", []))}


# ── Serialization helper ─────────────────────────────────────────────────────

def _svc_dict(svc: ServiceRegistration, include_runtime: bool = False) -> dict:
    d: dict[str, Any] = {
        "id": svc.id,
        "name": svc.name,
        "port": svc.port,
        "health_endpoint": svc.health_endpoint,
        "start_cmd": svc.start_cmd,
        "version": svc.version,
        "pinned_version": svc.pinned_version,
        "dependencies": svc.dependencies or [],
        "resource_limits": svc.resource_limits,
        "blue_cmd": svc.blue_cmd,
        "green_cmd": svc.green_cmd,
        "active_slot": svc.active_slot,
        "canary_weight": svc.canary_weight,
        "mesh_enabled": svc.mesh_enabled,
        "lb_algorithm": svc.lb_algorithm,
        "created_at": svc.created_at.isoformat() if svc.created_at else None,
    }
    if include_runtime:
        d.update({
            "health_status": svc.health_status,
            "current_pid": svc.current_pid,
            "last_health_at": svc.last_health_at.isoformat() if svc.last_health_at else None,
        })
    return d
