"""
First-run setup: default permissions, roles and the first administrator.

The server runs this by itself the first time it starts on an empty database
(see first_run_setup). To run it by hand, for example after an upgrade that
adds permissions: python scripts/seed.py (from the repository root).
"""
import asyncio
import logging

logger = logging.getLogger("bastion.seed")

# The placeholder that ships in config.py. An administrator is never created
# with it: the password would be public knowledge.
PLACEHOLDER_PASSWORD = "CHANGE-ME"
# The first administrator is only created with a password at least this long.
MIN_ADMIN_PASSWORD_LENGTH = 12


def usable_admin_password(password) -> bool:
    """True when the configured password is fit for the first administrator."""
    password = password or ""
    return password != PLACEHOLDER_PASSWORD and len(password.strip()) >= MIN_ADMIN_PASSWORD_LENGTH


def usable_admin_email(email) -> bool:
    """True when sign-in would accept the configured address (the login form's own check).

    An address such as admin@site.test or admin@localhost is refused at sign-in, so an
    administrator created with it could never sign in.
    """
    try:
        _EMAIL.validate_python(email or "")
    except ValidationError:
        return False
    return True

from database import async_session, init_db
from models.permission import Permission, Role, RolePermission, UserRole
from models.user import User
from pydantic import EmailStr, TypeAdapter, ValidationError
from sqlalchemy import select
from utils.security import hash_password

_EMAIL = TypeAdapter(EmailStr)

from config import get_settings

DEFAULT_PERMISSIONS = [
    ("user.read", "Read user profiles", "user"),
    ("user.list", "List all users", "user"),
    ("user.delete", "Delete users", "user"),
    ("user.manage", "Manage user accounts", "user"),
    ("team.create", "Create teams", "team"),
    ("team.manage", "Manage team settings", "team"),
    ("team.delete", "Delete teams", "team"),
    ("team.list_all", "List all teams (admin)", "team"),
    ("member.invite", "Invite team members", "team"),
    ("member.remove", "Remove team members", "team"),
    ("member.manage", "Manage member roles", "team"),
    ("app.register", "Register new apps", "app"),
    ("app.manage", "Manage apps", "app"),
    ("app.delete", "Delete apps", "app"),
    ("install.manage", "Manage app installs", "app"),
    ("role.manage", "Manage roles", "permission"),
    ("perm.manage", "Manage permission assignments", "permission"),
    ("audit.read", "Read audit logs", "audit"),
    ("audit.export", "Export audit logs", "audit"),
    ("sys.admin", "System administration", "system"),
    ("key.manage", "Manage API keys", "key"),
    # App update permissions
    ("product.manage", "Publish app updates and set rollouts", "product"),
    ("product.view", "View apps and updates", "product"),
]

DEFAULT_ROLES = [
    ("superadmin", "Full system access", [p[0] for p in DEFAULT_PERMISSIONS]),
    ("admin", "Organization admin", [
        "user.read", "user.list", "team.manage", "member.invite",
        "member.remove", "member.manage", "app.manage", "install.manage",
        "role.manage", "audit.read",
        "product.manage",
    ]),
    ("member", "Standard team member", ["user.read", "team.create", "product.view"]),
    ("viewer", "Read-only access", ["user.read", "product.view"]),
]


_SKIP_ADVICE = {
    "password": "set BASTION_SUPERADMIN_PASSWORD "
                f"({MIN_ADMIN_PASSWORD_LENGTH} or more characters), then start again",
    "email": "BASTION_SUPERADMIN_EMAIL is not an address sign-in accepts (reserved names "
             "such as .test or localhost are refused); set a real address, then start again",
}


def admin_skip_reason(settings):
    """Why the first administrator cannot be created: "password", "email" or None."""
    if not usable_admin_password(settings.superadmin_password):
        return "password"
    if not usable_admin_email(settings.superadmin_email):
        return "email"
    return None


async def seed_data(db=None):
    """Can be called standalone or from SYS.SEED command."""
    own_session = db is None
    if own_session:
        await init_db()
        session = async_session()
    else:
        session = db

    stats = {"permissions_created": 0, "roles_created": 0, "superadmin_created": False}

    try:
        # Create permissions
        perm_map = {}
        for code, desc, category in DEFAULT_PERMISSIONS:
            result = await session.execute(select(Permission).where(Permission.code == code))
            perm = result.scalar_one_or_none()
            if not perm:
                perm = Permission(code=code, description=desc, category=category)
                session.add(perm)
                await session.flush()
                stats["permissions_created"] += 1
                print(f"  + Permission: {code}")
            perm_map[code] = perm

        # Create roles
        role_map = {}
        for name, desc, perm_codes in DEFAULT_ROLES:
            result = await session.execute(
                select(Role).where(Role.name == name, Role.team_id.is_(None))
            )
            role = result.scalar_one_or_none()
            if not role:
                role = Role(name=name, description=desc, is_system=True)
                session.add(role)
                await session.flush()
                stats["roles_created"] += 1
                print(f"  + Role: {name}")

                # Link permissions
                for code in perm_codes:
                    if code in perm_map:
                        rp = RolePermission(role_id=role.id, permission_id=perm_map[code].id)
                        session.add(rp)
                await session.flush()
            else:
                # Update existing role: add any new permissions
                for code in perm_codes:
                    if code in perm_map:
                        existing_rp = await session.execute(
                            select(RolePermission).where(
                                RolePermission.role_id == role.id,
                                RolePermission.permission_id == perm_map[code].id
                            )
                        )
                        if not existing_rp.scalar_one_or_none():
                            rp = RolePermission(role_id=role.id, permission_id=perm_map[code].id)
                            session.add(rp)
                            print(f"  + RolePermission: {name} <- {code}")
                await session.flush()
            role_map[name] = role

        # Create superadmin user
        settings = get_settings()
        result = await session.execute(
            select(User).where((User.email == settings.superadmin_email) | (User.username == "admin"))
        )
        admin = result.scalar_one_or_none()
        skip = None if admin else admin_skip_reason(settings)
        if skip:
            stats["superadmin_skipped"] = skip
            print("  ! No administrator created: " + _SKIP_ADVICE[skip])
        elif not admin:
            admin = User(
                email=settings.superadmin_email,
                username="admin",
                password_hash=hash_password(settings.superadmin_password),
                display_name="System Admin",
                is_superadmin=True,
                is_active=True,
                email_verified=True,
            )
            session.add(admin)
            await session.flush()

            # Assign superadmin role
            if "superadmin" in role_map:
                ur = UserRole(user_id=admin.id, role_id=role_map["superadmin"].id)
                session.add(ur)
                await session.flush()

            stats["superadmin_created"] = True
            print(f"  + Superadmin: {settings.superadmin_email}")

        if own_session:
            await session.commit()
            print(f"\nSeed complete: {stats['permissions_created']} permissions, "
                  f"{stats['roles_created']} roles, superadmin={'created' if stats['superadmin_created'] else 'not created' if stats.get('superadmin_skipped') else 'exists'}")
    except Exception:
        if own_session:
            await session.rollback()
        raise
    finally:
        if own_session:
            await session.close()

    return stats


async def first_run_setup() -> dict | None:
    """Set up an empty database when the server starts. Does nothing once any user exists.

    Never stops the server from starting: several workers may start at once and
    only one of them can win the insert; the others find the work already done.
    """
    from sqlalchemy import func
    from sqlalchemy.exc import IntegrityError

    try:
        async with async_session() as session:
            users = (await session.execute(select(func.count()).select_from(User))).scalar_one()
        if users:
            return None
        stats = await seed_data()
    except IntegrityError:
        logger.info("First-run setup already done by another worker")
        return None
    except Exception:
        logger.exception("First-run setup failed; run scripts/seed.py by hand")
        return None
    if stats.get("superadmin_skipped") == "email":
        logger.warning(
            "No administrator account exists. BASTION_SUPERADMIN_EMAIL is not an address "
            "sign-in accepts (reserved names such as .test or localhost are refused). "
            "Set a real address and restart to create one."
        )
    elif stats.get("superadmin_skipped"):
        logger.warning(
            "No administrator account exists. Set BASTION_SUPERADMIN_PASSWORD "
            "(12 or more characters) and restart to create one."
        )
    elif stats.get("superadmin_created"):
        logger.info("First-run setup done: administrator %s created", get_settings().superadmin_email)
    return stats


async def main():
    print("Seeding Bastionary database...")
    await seed_data()


if __name__ == "__main__":
    asyncio.run(main())
