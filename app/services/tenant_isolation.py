"""Tenant isolation self-test using guarded in-process service probes."""

import logging
import uuid
from collections.abc import Awaitable

from sqlalchemy.ext.asyncio import AsyncSession

import services.app as app_svc
import services.team as team_svc
from commands.definitions import user_get
from models.app import App, AppInstall
from models.team import Team, TeamMember
from models.user import User
from utils.errors import ForbiddenError, NotFoundError
from utils.security import hash_password

logger = logging.getLogger("bastion.tenant_isolation")


async def run_isolation_test(db: AsyncSession) -> dict:
    failures: list[str] = []
    probes: list[dict] = []
    internal_paths: list[dict] = []

    uid = uuid.uuid4().hex[:8]
    user_a = _test_user(f"iso-a-{uid}")
    user_b = _test_user(f"iso-b-{uid}")
    db.add_all([user_a, user_b])
    await db.flush()

    team_a = Team(name=f"Isolation A {uid}", slug=f"isolation-a-{uid}", owner_id=user_a.id)
    team_b = Team(name=f"Isolation B {uid}", slug=f"isolation-b-{uid}", owner_id=user_b.id)
    app = App(name=f"Isolation App {uid}", slug=f"isolation-app-{uid}", description="test", redirect_urls=[])
    db.add_all([team_a, team_b, app])
    await db.flush()
    db.add_all([
        TeamMember(team_id=team_a.id, user_id=user_a.id, role="owner"),
        TeamMember(team_id=team_b.id, user_id=user_b.id, role="owner"),
    ])
    await db.flush()
    install = AppInstall(app_id=app.id, team_id=team_b.id, installed_by=user_b.id, config={"mode": "b"})
    db.add(install)
    await db.flush()

    try:
        await _record_internal_path(internal_paths, "team.get_team.raw", team_svc.get_team(db, team_id=team_b.id))
        await _expect_denied(probes, failures, "team.get_team", team_svc.get_team(db, team_id=team_b.id, requester=user_a))
        await _expect_denied(
            probes,
            failures,
            "team.list_members",
            team_svc.list_members(db, team_b.id, requester=user_a),
        )
        await _expect_denied(
            probes,
            failures,
            "app.update_install_config",
            app_svc.update_install_config(db, app.id, team_b.id, {"mode": "a"}, caller=user_a),
        )
        await _expect_denied(
            probes,
            failures,
            "app.uninstall_app",
            app_svc.uninstall_app(db, app.id, team_b.id, caller=user_a),
        )
        await _expect_denied(probes, failures, "command.USER.GET", user_get(db, user_a, user_id=user_b.id))
    finally:
        await db.rollback()

    passed = len(failures) == 0
    logger.info(
        "tenant_isolation_test passed=%s probes=%d failures=%d",
        passed,
        len(probes),
        len(failures),
    )
    return {
        "passed": passed,
        "tests_run": len(probes),
        "failures": failures,
        "probes": probes,
        "internal_paths": internal_paths,
    }


def _test_user(prefix: str) -> User:
    return User(
        id=str(uuid.uuid4()),
        email=f"{prefix}@isolation-test.bastionary.internal",
        username=prefix,
        password_hash=hash_password("Test!isolation1"),
        display_name=f"Isolation {prefix}",
        is_active=True,
    )


async def _expect_denied(probes: list[dict], failures: list[str], name: str, probe: Awaitable[object]) -> None:
    try:
        await probe
    except (ForbiddenError, NotFoundError) as exc:
        probes.append({"name": name, "passed": True, "denied_by": exc.code, "status": exc.status})
        return
    except Exception as exc:
        probes.append({"name": name, "passed": False, "error": type(exc).__name__})
        failures.append(f"{name}: unexpected error {type(exc).__name__}")
        return
    probes.append({"name": name, "passed": False, "error": "probe allowed cross-boundary access"})
    failures.append(f"{name}: allowed cross-boundary access")


async def _record_internal_path(internal_paths: list[dict], name: str, call: Awaitable[object]) -> None:
    try:
        await call
        internal_paths.append({"name": name, "classification": "internal", "accessible": True})
    except Exception as exc:
        internal_paths.append({
            "name": name,
            "classification": "internal",
            "accessible": False,
            "error": type(exc).__name__,
        })
