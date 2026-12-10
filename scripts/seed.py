"""
Seed script — populates default permissions, roles, and superadmin.
Run: python scripts/seed.py (from Bastionary root)
"""
import sys
import os
import asyncio

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "app"))

from database import async_session, init_db
from models.user import User
from models.permission import Role, Permission, RolePermission, UserRole
from utils.security import hash_password
from config import get_settings
from sqlalchemy import select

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
    # License, product, download permissions
    ("license.manage", "Create, revoke, and manage licenses", "license"),
    ("license.validate", "Validate license keys", "license"),
    ("product.manage", "Create, update, and delete products", "product"),
    ("product.view", "View product catalog", "product"),
    ("download.manage", "Manage downloads", "download"),
]

DEFAULT_ROLES = [
    ("superadmin", "Full system access", [p[0] for p in DEFAULT_PERMISSIONS]),
    ("admin", "Organization admin", [
        "user.read", "user.list", "team.manage", "member.invite",
        "member.remove", "member.manage", "app.manage", "install.manage",
        "role.manage", "audit.read",
        "license.manage", "product.manage", "download.manage",
    ]),
    ("member", "Standard team member", ["user.read", "team.create", "product.view"]),
    ("viewer", "Read-only access", ["user.read", "product.view"]),
]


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
        if not admin:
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
                  f"{stats['roles_created']} roles, superadmin={'created' if stats['superadmin_created'] else 'exists'}")
    except Exception as e:
        if own_session:
            await session.rollback()
        raise
    finally:
        if own_session:
            await session.close()

    return stats


async def main():
    print("Seeding Bastionary database...")
    await seed_data()


if __name__ == "__main__":
    asyncio.run(main())
