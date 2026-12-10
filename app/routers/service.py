"""SERVICE.* command router — service orchestration, deployments, discovery, and infra."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from middleware.auth import require_user as require_auth, require_superadmin
from utils.errors import BastionError, error_response, success_response
import services.service_manager as svc_mgr
import services.infra_manager as infra_mgr

router = APIRouter(prefix="/services", tags=["services", "orchestration"])


# ── Registry ──────────────────────────────────────────────────────────────────

@router.post("/register")
async def service_register(
    body: dict,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_superadmin),
):
    """Register a new service in the orchestration registry."""
    try:
        result = await svc_mgr.register_service(
            db,
            name=body["name"],
            port=body.get("port"),
            health_endpoint=body.get("health_endpoint"),
            start_cmd=body.get("start_cmd"),
            version=body.get("version"),
            dependencies=body.get("dependencies", []),
        )
        await db.commit()
        return success_response("SERVICE.REGISTER", result)
    except BastionError as e:
        return error_response("SERVICE.REGISTER", e.code, e.message)


@router.post("/unregister")
async def service_unregister(
    body: dict,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_superadmin),
):
    """Remove a service registration."""
    try:
        result = await svc_mgr.unregister_service(db, body["name"])
        await db.commit()
        return success_response("SERVICE.UNREGISTER", result)
    except BastionError as e:
        return error_response("SERVICE.UNREGISTER", e.code, e.message)


@router.get("/list")
async def service_list(
    db: AsyncSession = Depends(get_db),
    user=Depends(require_superadmin),
):
    """List all registered services with status."""
    try:
        result = await svc_mgr.list_services(db)
        return success_response("SERVICE.LIST", {"services": result})
    except BastionError as e:
        return error_response("SERVICE.LIST", e.code, e.message)


@router.get("/get")
async def service_get(
    name: str = Query(...),
    db: AsyncSession = Depends(get_db),
    user=Depends(require_superadmin),
):
    """Get details for one service."""
    try:
        result = await svc_mgr.get_service_detail(db, name)
        return success_response("SERVICE.GET", result)
    except BastionError as e:
        return error_response("SERVICE.GET", e.code, e.message)


# ── Lifecycle ─────────────────────────────────────────────────────────────────

@router.post("/start")
async def service_start(
    body: dict,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_superadmin),
):
    """Start a service (runs start_cmd via subprocess, tracks PID)."""
    try:
        result = await svc_mgr.start_service(db, body["name"])
        await db.commit()
        return success_response("SERVICE.START", result)
    except BastionError as e:
        return error_response("SERVICE.START", e.code, e.message)


@router.post("/stop")
async def service_stop(
    body: dict,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_superadmin),
):
    """Stop a service (SIGTERM → wait 5s → SIGKILL)."""
    try:
        result = await svc_mgr.stop_service(db, body["name"])
        await db.commit()
        return success_response("SERVICE.STOP", result)
    except BastionError as e:
        return error_response("SERVICE.STOP", e.code, e.message)


@router.post("/restart")
async def service_restart(
    body: dict,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_superadmin),
):
    """Stop then start a service."""
    try:
        result = await svc_mgr.restart_service(db, body["name"])
        await db.commit()
        return success_response("SERVICE.RESTART", result)
    except BastionError as e:
        return error_response("SERVICE.RESTART", e.code, e.message)


@router.get("/status")
async def service_status(
    name: str = Query(...),
    db: AsyncSession = Depends(get_db),
    user=Depends(require_superadmin),
):
    """Get real-time status (running/stopped/error, PID, uptime, last health check)."""
    try:
        result = await svc_mgr.get_status(db, name)
        return success_response("SERVICE.STATUS", result)
    except BastionError as e:
        return error_response("SERVICE.STATUS", e.code, e.message)


# ── Health ────────────────────────────────────────────────────────────────────

@router.post("/health")
async def service_health(
    body: dict,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_superadmin),
):
    """Trigger immediate health check (HTTP GET to health_endpoint)."""
    try:
        result = await svc_mgr.health_check(db, body["name"])
        await db.commit()
        return success_response("SERVICE.HEALTH", result)
    except BastionError as e:
        return error_response("SERVICE.HEALTH", e.code, e.message)


@router.post("/health-all")
async def service_health_all(
    db: AsyncSession = Depends(get_db),
    user=Depends(require_superadmin),
):
    """Health check all registered services."""
    try:
        result = await svc_mgr.health_check_all(db)
        await db.commit()
        return success_response("SERVICE.HEALTH_ALL", {"results": result})
    except BastionError as e:
        return error_response("SERVICE.HEALTH_ALL", e.code, e.message)


# ── Logs ──────────────────────────────────────────────────────────────────────

@router.get("/logs")
async def service_logs(
    name: str = Query(...),
    lines: int = Query(50),
    db: AsyncSession = Depends(get_db),
    user=Depends(require_superadmin),
):
    """Get last N lines of service stdout/stderr."""
    try:
        result = await svc_mgr.get_logs(db, name, lines)
        return success_response("SERVICE.LOGS", result)
    except BastionError as e:
        return error_response("SERVICE.LOGS", e.code, e.message)


# ── Config ────────────────────────────────────────────────────────────────────

@router.post("/config/set")
async def service_config_set(
    body: dict,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_superadmin),
):
    """Store key=value config for a service (encrypted at rest)."""
    try:
        result = await svc_mgr.config_set(db, body["service_name"], body["key"], body["value"])
        await db.commit()
        return success_response("SERVICE.CONFIG_SET", result)
    except BastionError as e:
        return error_response("SERVICE.CONFIG_SET", e.code, e.message)


@router.post("/config/get")
async def service_config_get(
    body: dict,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_superadmin),
):
    """Retrieve config for a service (RBAC-gated to superadmin)."""
    try:
        result = await svc_mgr.config_get(db, body["service_name"], body["key"])
        return success_response("SERVICE.CONFIG_GET", result)
    except BastionError as e:
        return error_response("SERVICE.CONFIG_GET", e.code, e.message)


@router.get("/config/list")
async def service_config_list(
    service_name: str = Query(...),
    db: AsyncSession = Depends(get_db),
    user=Depends(require_superadmin),
):
    """List config keys for a service (values not returned)."""
    try:
        result = await svc_mgr.config_list(db, service_name)
        return success_response("SERVICE.CONFIG_LIST", result)
    except BastionError as e:
        return error_response("SERVICE.CONFIG_LIST", e.code, e.message)


# ── Dependency checking ───────────────────────────────────────────────────────

@router.post("/deps-check")
async def service_deps_check(
    body: dict,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_superadmin),
):
    """Verify all dependencies for a service are running before starting."""
    try:
        result = await svc_mgr.deps_check(db, body["name"])
        return success_response("SERVICE.DEPS_CHECK", result)
    except BastionError as e:
        return error_response("SERVICE.DEPS_CHECK", e.code, e.message)


# ── Stacks ────────────────────────────────────────────────────────────────────

@router.post("/stack/define")
async def service_stack_define(
    body: dict,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_superadmin),
):
    """Define a named stack (list of service names + order)."""
    try:
        result = await svc_mgr.stack_define(db, body["stack_name"], body["services"])
        await db.commit()
        return success_response("SERVICE.STACK_DEFINE", result)
    except BastionError as e:
        return error_response("SERVICE.STACK_DEFINE", e.code, e.message)


@router.get("/stack/list")
async def service_stack_list(
    db: AsyncSession = Depends(get_db),
    user=Depends(require_superadmin),
):
    """List defined stacks."""
    try:
        result = await svc_mgr.stack_list(db)
        return success_response("SERVICE.STACK_LIST", {"stacks": result})
    except BastionError as e:
        return error_response("SERVICE.STACK_LIST", e.code, e.message)


@router.post("/stack/start")
async def service_start_stack(
    body: dict,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_superadmin),
):
    """Start a named stack of services in dependency order."""
    try:
        result = await svc_mgr.start_stack(db, body["stack_name"])
        await db.commit()
        return success_response("SERVICE.START_STACK", {"results": result})
    except BastionError as e:
        return error_response("SERVICE.START_STACK", e.code, e.message)


@router.post("/stack/stop")
async def service_stop_stack(
    body: dict,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_superadmin),
):
    """Stop a named stack in reverse dependency order."""
    try:
        result = await svc_mgr.stop_stack(db, body["stack_name"])
        await db.commit()
        return success_response("SERVICE.STOP_STACK", {"results": result})
    except BastionError as e:
        return error_response("SERVICE.STOP_STACK", e.code, e.message)


# ── Version management ────────────────────────────────────────────────────────

@router.post("/version-pin")
async def service_version_pin(
    body: dict,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_superadmin),
):
    """Pin a service to a specific version."""
    try:
        result = await svc_mgr.version_pin(db, body["name"], body["version"])
        await db.commit()
        return success_response("SERVICE.VERSION_PIN", result)
    except BastionError as e:
        return error_response("SERVICE.VERSION_PIN", e.code, e.message)


@router.post("/rollback")
async def service_rollback(
    body: dict,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_superadmin),
):
    """Stop current version, start previous pinned version."""
    try:
        result = await svc_mgr.rollback(db, body["name"])
        await db.commit()
        return success_response("SERVICE.ROLLBACK", result)
    except BastionError as e:
        return error_response("SERVICE.ROLLBACK", e.code, e.message)


# ── Resource limits ────────────────────────────────────────────────────────────

@router.post("/resource/set")
async def service_resource_set(
    body: dict,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_superadmin),
):
    """Set CPU shares, memory_mb, and max_open_files resource limits for a service.
    Limits are applied at next start via ulimit/preexec_fn (Linux) or advisory (Windows).

    Body: {name, cpu_shares?, memory_mb?, max_open_files?}

    Happy path: returns {name, resource_limits}
    Error path: NOT_FOUND if service not registered
    """
    try:
        result = await svc_mgr.resource_set(
            db,
            name=body["name"],
            cpu_shares=body.get("cpu_shares"),
            memory_mb=body.get("memory_mb"),
            max_open_files=body.get("max_open_files"),
        )
        await db.commit()
        return success_response("SERVICE.RESOURCE.SET", result)
    except BastionError as e:
        return error_response("SERVICE.RESOURCE.SET", e.code, e.message)


# ── Rolling update ─────────────────────────────────────────────────────────────

@router.post("/update/rolling")
async def service_update_rolling(
    body: dict,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_superadmin),
):
    """Rolling update: replace start_cmd, restart with health-check gate.

    Body: {name, new_cmd, batch_size?}

    Happy path: {status: "complete", steps: [...]}
    Error path: status "rolled_back" with steps if health check fails
    """
    try:
        result = await svc_mgr.update_rolling(
            db,
            name=body["name"],
            new_cmd=body["new_cmd"],
            batch_size=body.get("batch_size", 1),
        )
        await db.commit()
        return success_response("SERVICE.UPDATE.ROLLING", result)
    except BastionError as e:
        return error_response("SERVICE.UPDATE.ROLLING", e.code, e.message)


# ── Blue/green deployment ──────────────────────────────────────────────────────

@router.post("/update/bluegreen")
async def service_update_bluegreen(
    body: dict,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_superadmin),
):
    """Blue/green deployment: configure slots, swap active slot with health gate.

    Body: {name, blue_cmd?, green_cmd?}

    Happy path: {status: "complete", active_slot: "green"|"blue", steps: [...]}
    Error path: status "rolled_back" if health check fails after slot start
    """
    try:
        result = await svc_mgr.update_bluegreen(
            db,
            name=body["name"],
            blue_cmd=body.get("blue_cmd"),
            green_cmd=body.get("green_cmd"),
        )
        await db.commit()
        return success_response("SERVICE.UPDATE.BLUEGREEN", result)
    except BastionError as e:
        return error_response("SERVICE.UPDATE.BLUEGREEN", e.code, e.message)


# ── Canary ─────────────────────────────────────────────────────────────────────

@router.post("/canary")
async def service_canary(
    body: dict,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_superadmin),
):
    """Set canary traffic weight (0-100) for a service. Advisory for upstream LB.

    Body: {name, weight}

    Happy path: {name, canary_weight}
    Error path: INVALID_WEIGHT if weight not 0-100
    """
    try:
        result = await svc_mgr.canary_set(db, name=body["name"], weight=int(body["weight"]))
        await db.commit()
        return success_response("SERVICE.CANARY", result)
    except BastionError as e:
        return error_response("SERVICE.CANARY", e.code, e.message)


# ── Service discovery ──────────────────────────────────────────────────────────

@router.post("/discover/register")
async def service_discover_register(
    body: dict,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_superadmin),
):
    """Register or update a service in the discovery registry.

    Body: {name, host, port?, metadata?}

    Happy path: {name, host, port, metadata}
    Error path: validation errors on missing fields
    """
    try:
        result = await svc_mgr.discovery_register(
            db,
            name=body["name"],
            host=body["host"],
            port=body.get("port"),
            metadata=body.get("metadata"),
        )
        await db.commit()
        return success_response("SERVICE.DISCOVER", result)
    except BastionError as e:
        return error_response("SERVICE.DISCOVER", e.code, e.message)


@router.get("/discover/lookup")
async def service_discover_lookup(
    name: str = Query(...),
    db: AsyncSession = Depends(get_db),
    user=Depends(require_superadmin),
):
    """Look up a service by name in the discovery registry.

    Happy path: {name, host, port, healthy, metadata}
    Error path: NOT_FOUND if not registered
    """
    try:
        result = await svc_mgr.discovery_lookup(db, name)
        return success_response("SERVICE.DISCOVER", result)
    except BastionError as e:
        return error_response("SERVICE.DISCOVER", e.code, e.message)


@router.post("/discover/deregister")
async def service_discover_deregister(
    body: dict,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_superadmin),
):
    """Remove a service from the discovery registry.

    Body: {name}

    Happy path: {deregistered: name}
    Error path: NOT_FOUND
    """
    try:
        result = await svc_mgr.discovery_deregister(db, body["name"])
        await db.commit()
        return success_response("SERVICE.DISCOVER", result)
    except BastionError as e:
        return error_response("SERVICE.DISCOVER", e.code, e.message)


@router.get("/discover/list")
async def service_discover_list(
    db: AsyncSession = Depends(get_db),
    user=Depends(require_superadmin),
):
    """List all entries in the service discovery registry."""
    try:
        result = await svc_mgr.discovery_list(db)
        return success_response("SERVICE.DISCOVER", {"entries": result})
    except BastionError as e:
        return error_response("SERVICE.DISCOVER", e.code, e.message)


# ── Service mesh ───────────────────────────────────────────────────────────────

@router.post("/mesh/enable")
async def service_mesh_enable(
    body: dict,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_superadmin),
):
    """Enable service mesh (sidecar proxy) for a service.

    Body: {name, sidecar_config?}

    Happy path: {name, mesh_enabled: true, sidecar_config}
    Error path: NOT_FOUND
    """
    try:
        result = await svc_mgr.mesh_enable(db, name=body["name"], sidecar_config=body.get("sidecar_config"))
        await db.commit()
        return success_response("SERVICE.MESH.ENABLE", result)
    except BastionError as e:
        return error_response("SERVICE.MESH.ENABLE", e.code, e.message)


@router.post("/mesh/disable")
async def service_mesh_disable(
    body: dict,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_superadmin),
):
    """Disable service mesh for a service.

    Body: {name}

    Happy path: {name, mesh_enabled: false}
    Error path: NOT_FOUND
    """
    try:
        result = await svc_mgr.mesh_disable(db, name=body["name"])
        await db.commit()
        return success_response("SERVICE.MESH.DISABLE", result)
    except BastionError as e:
        return error_response("SERVICE.MESH.DISABLE", e.code, e.message)


# ── Load balancer hints ────────────────────────────────────────────────────────

@router.post("/lb/set")
async def service_lb_set(
    body: dict,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_superadmin),
):
    """Set load balancer algorithm hint for a service.

    Body: {name, algorithm}  — algorithm: round-robin | least-conn | ip-hash

    Happy path: {name, lb_algorithm}
    Error path: INVALID_LB_ALGO | NOT_FOUND
    """
    try:
        result = await svc_mgr.lb_set(db, name=body["name"], algorithm=body["algorithm"])
        await db.commit()
        return success_response("SERVICE.LB.SET", result)
    except BastionError as e:
        return error_response("SERVICE.LB.SET", e.code, e.message)


# ── Secret rotation ────────────────────────────────────────────────────────────

@router.post("/secrets/rotate")
async def secret_rotate(
    body: dict,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_superadmin),
):
    """Re-encrypt all config values for a service and send SIGHUP for zero-downtime reload.

    Body: {service_name}

    Happy path: {service, rotated_keys, sighup_sent}
    Error path: CONFIG_ERROR if encryption key missing
    """
    try:
        result = await svc_mgr.secret_rotate(
            db,
            service_name=body["service_name"],
            actor_user_id=str(user.id) if user else None,
        )
        await db.commit()
        return success_response("SECRET.ROTATE", result)
    except BastionError as e:
        return error_response("SECRET.ROTATE", e.code, e.message)


@router.post("/secrets/lease")
async def secret_lease(
    body: dict,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_superadmin),
):
    """Set a TTL lease on a service config key. Access after expiry returns LEASE_EXPIRED.

    Body: {service_name, key, ttl_seconds}

    Happy path: {service, key, expires_at, ttl_seconds}
    Error path: validation errors
    """
    try:
        result = await svc_mgr.secret_lease(
            db,
            service_name=body["service_name"],
            key=body["key"],
            ttl_seconds=int(body["ttl_seconds"]),
            actor_user_id=str(user.id) if user else None,
        )
        await db.commit()
        return success_response("SECRET.LEASE", result)
    except BastionError as e:
        return error_response("SECRET.LEASE", e.code, e.message)


@router.get("/secrets/audit")
async def secret_audit(
    service_name: str = Query(None),
    key: str = Query(None),
    limit: int = Query(100),
    db: AsyncSession = Depends(get_db),
    user=Depends(require_superadmin),
):
    """Return secret audit log. Filter by service_name and/or key.

    Happy path: [{id, service, key, action, actor_user_id, detail, occurred_at}]
    Error path: none (returns empty list)
    """
    try:
        result = await svc_mgr.secret_audit(db, service_name=service_name, key=key, limit=limit)
        return success_response("SECRET.AUDIT", {"entries": result})
    except BastionError as e:
        return error_response("SECRET.AUDIT", e.code, e.message)


# ── Health dashboard ───────────────────────────────────────────────────────────

@router.get("/health-dashboard")
async def health_dashboard(
    db: AsyncSession = Depends(get_db),
    user=Depends(require_superadmin),
):
    """Aggregate health dashboard across all services.

    Happy path: {total, healthy, unhealthy, services: [...]}
    Error path: none
    """
    try:
        result = await svc_mgr.health_dashboard(db)
        return success_response("HEALTH.DASHBOARD", result)
    except BastionError as e:
        return error_response("HEALTH.DASHBOARD", e.code, e.message)


# ── Log aggregation ────────────────────────────────────────────────────────────

@router.post("/log-aggregate")
async def log_aggregate(
    body: dict,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_superadmin),
):
    """Tail logs from multiple services simultaneously.

    Body: {names: [str, ...], lines?: int}

    Happy path: [{service, lines: [str, ...]}, ...]
    Error path: individual services get {service, error: "not_found"}
    """
    try:
        result = await svc_mgr.log_aggregate(
            db,
            names=body["names"],
            lines=body.get("lines", 50),
        )
        return success_response("LOG.AGGREGATE", {"results": result})
    except BastionError as e:
        return error_response("LOG.AGGREGATE", e.code, e.message)


# ── Config template ────────────────────────────────────────────────────────────

@router.post("/config/template")
async def config_template(
    body: dict,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_superadmin),
):
    """Render a Jinja2 config template with service config + env substitution.

    Body: {service_name, template}
    Template variables: {{config.KEY}}, {{env.VAR}}, {{service.name}}, {{service.port}}

    Happy path: {service, rendered: str}
    Error path: MISSING_DEP if jinja2 not installed
    """
    try:
        result = await svc_mgr.config_template_render(
            db,
            service_name=body["service_name"],
            template=body["template"],
        )
        return success_response("CONFIG.TEMPLATE", result)
    except BastionError as e:
        return error_response("CONFIG.TEMPLATE", e.code, e.message)


# ── Backup / restore ───────────────────────────────────────────────────────────

@router.post("/backup")
async def backup_service(
    body: dict,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_superadmin),
):
    """Snapshot service state (registration + config + stacks) to a named backup.

    Body: {service_name, name}

    Happy path: {backup_id, name, service}
    Error path: NOT_FOUND if service not registered
    """
    try:
        result = await svc_mgr.backup_service(
            db,
            service_name=body["service_name"],
            backup_name=body["name"],
        )
        await db.commit()
        return success_response("BACKUP.SERVICE", result)
    except BastionError as e:
        return error_response("BACKUP.SERVICE", e.code, e.message)


@router.post("/restore")
async def restore_service(
    body: dict,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_superadmin),
):
    """Restore service state from a backup snapshot.

    Body: {backup_id}

    Happy path: {restored: service_name, backup_id, config_keys: int}
    Error path: NOT_FOUND if backup_id invalid
    """
    try:
        result = await svc_mgr.restore_service(db, backup_id=body["backup_id"])
        await db.commit()
        return success_response("RESTORE.SERVICE", result)
    except BastionError as e:
        return error_response("RESTORE.SERVICE", e.code, e.message)


# ── CERT management ────────────────────────────────────────────────────────────

@router.post("/certs/issue")
async def cert_issue(
    body: dict,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_superadmin),
):
    """Issue a TLS certificate for a domain (self-signed or ACME/Let's Encrypt).

    Body: {domain, use_acme?: bool, contact_email?: str, auto_renew?: bool}

    Happy path: {domain, issuer, expires_at, auto_renew}
    Error path: CONFLICT if cert already exists; MISSING_DEP if cryptography not installed
    """
    try:
        result = await infra_mgr.cert_issue(
            db,
            domain=body["domain"],
            use_acme=body.get("use_acme", False),
            contact_email=body.get("contact_email"),
            auto_renew=body.get("auto_renew", True),
        )
        await db.commit()
        return success_response("CERT.ISSUE", result)
    except BastionError as e:
        return error_response("CERT.ISSUE", e.code, e.message)


@router.post("/certs/renew")
async def cert_renew(
    body: dict,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_superadmin),
):
    """Renew an existing certificate (replaces cert + key in place).

    Body: {domain}

    Happy path: {domain, issuer, expires_at, renewed: true}
    Error path: NOT_FOUND if domain not in cert store
    """
    try:
        result = await infra_mgr.cert_renew(db, domain=body["domain"])
        await db.commit()
        return success_response("CERT.RENEW", result)
    except BastionError as e:
        return error_response("CERT.RENEW", e.code, e.message)


@router.get("/certs/list")
async def cert_list(
    db: AsyncSession = Depends(get_db),
    user=Depends(require_superadmin),
):
    """List all certificates with domain, issuer, expiry, and days until expiry.

    Happy path: [{domain, issuer, expires_at, days_until_expiry, auto_renew, issued_at}]
    Error path: none
    """
    try:
        result = await infra_mgr.cert_list(db)
        return success_response("CERT.LIST", {"certs": result})
    except BastionError as e:
        return error_response("CERT.LIST", e.code, e.message)


# ── Network namespaces ─────────────────────────────────────────────────────────

@router.post("/network/create")
async def network_create(
    body: dict,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_superadmin),
):
    """Create a virtual network namespace (ip netns on Linux; advisory on other OS).

    Body: {name, cidr?, metadata?}

    Happy path: {name, cidr, os_namespace_created: bool}
    Error path: CONFLICT if name already exists
    """
    try:
        result = await infra_mgr.network_create(
            db,
            name=body["name"],
            cidr=body.get("cidr"),
            metadata=body.get("metadata"),
        )
        await db.commit()
        return success_response("NETWORK.CREATE", result)
    except BastionError as e:
        return error_response("NETWORK.CREATE", e.code, e.message)


@router.post("/network/delete")
async def network_delete(
    body: dict,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_superadmin),
):
    """Delete a virtual network namespace.

    Body: {name}

    Happy path: {deleted: name}
    Error path: NOT_FOUND
    """
    try:
        result = await infra_mgr.network_delete(db, name=body["name"])
        await db.commit()
        return success_response("NETWORK.DELETE", result)
    except BastionError as e:
        return error_response("NETWORK.DELETE", e.code, e.message)


@router.get("/network/list")
async def network_list(
    db: AsyncSession = Depends(get_db),
    user=Depends(require_superadmin),
):
    """List all network namespaces.

    Happy path: [{name, cidr, metadata, created_at}]
    Error path: none
    """
    try:
        result = await infra_mgr.network_list(db)
        return success_response("NETWORK.LIST", {"networks": result})
    except BastionError as e:
        return error_response("NETWORK.LIST", e.code, e.message)
