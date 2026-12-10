"""LDAP/Active Directory federation service — multi-tenant per-org directory management."""
from __future__ import annotations
import logging
from typing import Optional
from datetime import datetime
import uuid

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from config import get_settings
from models.enterprise import LdapDirectoryConfig
from models.organization import Organization
from models.user import User
from utils.errors import BastionError
from services.encryption import encrypt_field, decrypt_field

logger = logging.getLogger("bastion.ldap")


async def create_config(
    db: AsyncSession,
    org_id: str,
    name: str,
    vendor: str = "ldap",
    host: str = None,
    port: int = 389,
    use_ssl: bool = False,
    start_tls: bool = False,
    bind_dn: Optional[str] = None,
    bind_password: Optional[str] = None,
    base_dn: str = None,
    user_search_base: Optional[str] = None,
    user_filter: str = "(uid={username})",
    attributes: Optional[dict] = None,
    enabled: bool = True,
    **kwargs
) -> dict:
    """Create a new LDAP directory configuration scoped to an organization."""
    try:
        # Validate organization exists
        org = await db.get(Organization, org_id)
        if not org:
            raise BastionError("ORG_NOT_FOUND", "Organization not found")

        # Encrypt bind password if provided
        encrypted_pwd = None
        if bind_password:
            encrypted_pwd = encrypt_field(bind_password)

        # Create config
        config = LdapDirectoryConfig(
            id=str(uuid.uuid4()),
            org_id=org_id,
            name=name,
            vendor=vendor,
            host=host,
            port=port,
            use_ssl=use_ssl,
            start_tls=start_tls,
            bind_dn=bind_dn,
            encrypted_bind_password=encrypted_pwd,
            base_dn=base_dn,
            user_search_base=user_search_base or base_dn,
            user_filter=user_filter,
            attributes_json=attributes or {},
            enabled=enabled,
        )

        db.add(config)
        await db.commit()
        await db.refresh(config)

        return {
            "id": config.id,
            "org_id": config.org_id,
            "name": config.name,
            "vendor": config.vendor,
            "host": config.host,
            "port": config.port,
            "use_ssl": config.use_ssl,
            "start_tls": config.start_tls,
            "bind_dn": config.bind_dn,
            "base_dn": config.base_dn,
            "user_search_base": config.user_search_base,
            "user_filter": config.user_filter,
            "attributes": config.attributes_json,
            "enabled": config.enabled,
            "created_at": config.created_at.isoformat() if config.created_at else None,
        }
    except BastionError:
        raise
    except Exception as e:
        logger.exception("Failed to create LDAP config")
        raise BastionError("LDAP_CONFIG_CREATE_ERROR", f"Failed to create config: {str(e)}")


async def list_configs(db: AsyncSession, org_id: str) -> list[dict]:
    """List all LDAP directory configurations for an organization."""
    try:
        result = await db.execute(
            select(LdapDirectoryConfig)
            .where(LdapDirectoryConfig.org_id == org_id)
            .order_by(LdapDirectoryConfig.created_at.desc())
        )
        configs = result.scalars().all()

        return [
            {
                "id": c.id,
                "org_id": c.org_id,
                "name": c.name,
                "vendor": c.vendor,
                "host": c.host,
                "port": c.port,
                "use_ssl": c.use_ssl,
                "start_tls": c.start_tls,
                "bind_dn": c.bind_dn,
                "base_dn": c.base_dn,
                "user_search_base": c.user_search_base,
                "user_filter": c.user_filter,
                "attributes": c.attributes_json,
                "enabled": c.enabled,
                "created_at": c.created_at.isoformat() if c.created_at else None,
                "updated_at": c.updated_at.isoformat() if c.updated_at else None,
            }
            for c in configs
        ]
    except Exception as e:
        logger.exception("Failed to list LDAP configs")
        raise BastionError("LDAP_CONFIG_LIST_ERROR", f"Failed to list configs: {str(e)}")


async def get_config(db: AsyncSession, config_id: str) -> dict:
    """Get a single LDAP directory configuration by ID."""
    try:
        config = await db.get(LdapDirectoryConfig, config_id)
        if not config:
            raise BastionError("LDAP_CONFIG_NOT_FOUND", "Configuration not found")

        return {
            "id": config.id,
            "org_id": config.org_id,
            "name": config.name,
            "vendor": config.vendor,
            "host": config.host,
            "port": config.port,
            "use_ssl": config.use_ssl,
            "start_tls": config.start_tls,
            "bind_dn": config.bind_dn,
            "base_dn": config.base_dn,
            "user_search_base": config.user_search_base,
            "user_filter": config.user_filter,
            "attributes": config.attributes_json,
            "enabled": config.enabled,
            "created_at": config.created_at.isoformat() if config.created_at else None,
            "updated_at": config.updated_at.isoformat() if config.updated_at else None,
        }
    except BastionError:
        raise
    except Exception as e:
        logger.exception("Failed to get LDAP config")
        raise BastionError("LDAP_CONFIG_GET_ERROR", f"Failed to get config: {str(e)}")


async def update_config(db: AsyncSession, config_id: str, params: dict) -> dict:
    """Update an existing LDAP directory configuration."""
    try:
        config = await db.get(LdapDirectoryConfig, config_id)
        if not config:
            raise BastionError("LDAP_CONFIG_NOT_FOUND", "Configuration not found")

        # Handle password encryption if provided
        if "bind_password" in params and params["bind_password"]:
            params["encrypted_bind_password"] = encrypt_field(params["bind_password"])
            del params["bind_password"]

        # Map 'attributes' to 'attributes_json' for the model
        if "attributes" in params:
            params["attributes_json"] = params.pop("attributes")

        # Update fields
        for key, value in params.items():
            if key not in ["config_id", "org_id"] and hasattr(config, key):
                setattr(config, key, value)

        config.updated_at = datetime.utcnow()
        await db.commit()
        await db.refresh(config)

        return {
            "id": config.id,
            "org_id": config.org_id,
            "name": config.name,
            "vendor": config.vendor,
            "host": config.host,
            "port": config.port,
            "use_ssl": config.use_ssl,
            "start_tls": config.start_tls,
            "bind_dn": config.bind_dn,
            "base_dn": config.base_dn,
            "user_search_base": config.user_search_base,
            "user_filter": config.user_filter,
            "attributes": config.attributes_json,
            "enabled": config.enabled,
            "created_at": config.created_at.isoformat() if config.created_at else None,
            "updated_at": config.updated_at.isoformat() if config.updated_at else None,
        }
    except BastionError:
        raise
    except Exception as e:
        logger.exception("Failed to update LDAP config")
        raise BastionError("LDAP_CONFIG_UPDATE_ERROR", f"Failed to update config: {str(e)}")


async def delete_config(db: AsyncSession, config_id: str) -> dict:
    """Delete an LDAP directory configuration."""
    try:
        config = await db.get(LdapDirectoryConfig, config_id)
        if not config:
            raise BastionError("LDAP_CONFIG_NOT_FOUND", "Configuration not found")

        config_name = config.name
        await db.delete(config)
        await db.commit()

        return {
            "id": config_id,
            "deleted": True,
            "message": f"LDAP config '{config_name}' deleted",
        }
    except BastionError:
        raise
    except Exception as e:
        logger.exception("Failed to delete LDAP config")
        raise BastionError("LDAP_CONFIG_DELETE_ERROR", f"Failed to delete config: {str(e)}")


async def test_connection(db: AsyncSession, config_id: str) -> dict:
    """Test LDAP directory connection using stored configuration."""
    try:
        config = await db.get(LdapDirectoryConfig, config_id)
        if not config:
            raise BastionError("LDAP_CONFIG_NOT_FOUND", "Configuration not found")

        if not config.enabled:
            raise BastionError("LDAP_CONFIG_DISABLED", "Configuration is disabled")

        try:
            import ldap3
        except ImportError:
            raise BastionError("LDAP_UNAVAILABLE", "ldap3 not installed")

        try:
            # Decrypt password if needed for connection
            decrypted_pwd = None
            if config.encrypted_bind_password:
                decrypted_pwd = decrypt_field(config.encrypted_bind_password)

            # Test connection
            server = ldap3.Server(
                config.host,
                port=config.port,
                use_ssl=config.use_ssl,
                get_info=ldap3.ALL,
            )
            conn = ldap3.Connection(
                server,
                user=config.bind_dn,
                password=decrypted_pwd,
                auto_bind=True,
            )

            if not conn.bound:
                return {
                    "status": "failed",
                    "error": "Failed to bind to LDAP server",
                }

            conn.unbind()

            return {
                "status": "ok",
                "message": "LDAP connection successful",
                "vendor": config.vendor,
                "host": config.host,
            }
        except ldap3.core.exceptions.LDAPBindError as e:
            logger.warning(f"LDAP bind error for config {config_id}: {str(e)}")
            return {
                "status": "failed",
                "error": f"LDAP bind failed: {str(e)}",
            }
        except Exception as e:
            logger.exception(f"LDAP connection test failed for config {config_id}")
            return {
                "status": "failed",
                "error": f"Connection test error: {str(e)}",
            }
    except BastionError:
        raise
    except Exception as e:
        logger.exception("Failed to test LDAP connection")
        raise BastionError("LDAP_TEST_ERROR", f"Failed to test connection: {str(e)}")


async def sync_directory_users(
    db: AsyncSession,
    config_id: str,
    limit: int = 25,
    dry_run: bool = True,
) -> dict:
    """Sync users from LDAP directory into the organization."""
    try:
        config = await db.get(LdapDirectoryConfig, config_id)
        if not config:
            raise BastionError("LDAP_CONFIG_NOT_FOUND", "Configuration not found")

        if not config.enabled:
            raise BastionError("LDAP_CONFIG_DISABLED", "Configuration is disabled")

        try:
            import ldap3
        except ImportError:
            raise BastionError("LDAP_UNAVAILABLE", "ldap3 not installed")

        created_users = []
        updated_users = []
        errors = []

        try:
            # Decrypt password for connection
            decrypted_pwd = None
            if config.encrypted_bind_password:
                decrypted_pwd = decrypt_field(config.encrypted_bind_password)

            # Connect to LDAP
            server = ldap3.Server(
                config.host,
                port=config.port,
                use_ssl=config.use_ssl,
            )
            conn = ldap3.Connection(
                server,
                user=config.bind_dn,
                password=decrypted_pwd,
                auto_bind=True,
            )

            if not conn.bound:
                raise BastionError("LDAP_BIND_ERROR", "Failed to bind to LDAP server")

            # Search for users
            search_base = config.user_search_base or config.base_dn
            search_filter = config.user_filter or "(objectClass=person)"

            conn.search(
                search_base=search_base,
                search_filter=search_filter,
                attributes=ldap3.ALL_ATTRIBUTES,
                size_limit=limit,
            )

            if not conn.entries:
                conn.unbind()
                return {
                    "status": "ok",
                    "message": "No users found in LDAP directory",
                    "created": 0,
                    "updated": 0,
                    "errors": 0,
                    "dry_run": dry_run,
                }

            # Process found users
            for entry in conn.entries[:limit]:
                try:
                    # Extract attributes
                    dn = entry.entry_dn
                    username = entry.uid.value if hasattr(entry, "uid") else dn.split(",")[0].split("=")[-1]
                    email = entry.mail.value if hasattr(entry, "mail") else None
                    full_name = entry.cn.value if hasattr(entry, "cn") else username

                    # Check if user exists
                    result = await db.execute(
                        select(User).where(User.email == email)
                    )
                    existing_user = result.scalars().first()

                    if existing_user:
                        # Update existing user
                        existing_user.display_name = full_name
                        updated_users.append({
                            "username": username,
                            "email": email,
                            "action": "updated",
                        })
                    else:
                        # Create new user
                        new_user = User(
                            id=str(uuid.uuid4()),
                            org_id=config.org_id,
                            email=email or f"{username}@ldap.local",
                            display_name=full_name,
                            password_hash=None,
                            is_active=True,
                            email_verified=True,
                        )
                        db.add(new_user)
                        created_users.append({
                            "username": username,
                            "email": email,
                            "action": "created",
                        })

                except Exception as e:
                    logger.warning(f"Error processing LDAP entry {dn}: {str(e)}")
                    errors.append({
                        "dn": dn,
                        "error": str(e),
                    })

            # Commit if not dry run
            if not dry_run and (created_users or updated_users):
                await db.commit()

            conn.unbind()

            return {
                "status": "ok",
                "message": f"Synced {len(created_users) + len(updated_users)} users from LDAP",
                "created": len(created_users),
                "updated": len(updated_users),
                "errors": len(errors),
                "dry_run": dry_run,
                "created_users": created_users[:10],  # Limit to first 10 in response
                "error_details": errors[:5],  # Limit to first 5 errors
            }

        except ldap3.core.exceptions.LDAPBindError as e:
            logger.exception("LDAP bind error during sync")
            raise BastionError("LDAP_BIND_ERROR", f"Failed to bind during sync: {str(e)}")
        except Exception as e:
            logger.exception("LDAP sync error")
            raise BastionError("LDAP_SYNC_ERROR", f"Sync failed: {str(e)}")

    except BastionError:
        raise
    except Exception as e:
        logger.exception("Failed to sync LDAP users")
        raise BastionError("LDAP_SYNC_ERROR", f"Failed to sync users: {str(e)}")


# Legacy single-tenant functions (kept for backward compatibility)

def _get_config():
    """Get global LDAP config from environment variables (legacy)."""
    s = get_settings()
    return {
        "host": getattr(s, "ldap_host", None),
        "port": int(getattr(s, "ldap_port", 389)),
        "use_ssl": getattr(s, "ldap_use_ssl", False),
        "bind_dn": getattr(s, "ldap_bind_dn", None),
        "bind_password": getattr(s, "ldap_bind_password", None),
        "base_dn": getattr(s, "ldap_base_dn", None),
        "user_filter": getattr(s, "ldap_user_filter", "(uid={username})"),
    }


async def authenticate(
    db: AsyncSession,
    username: str,
    password: str,
    config_id: str | None = None,
    org_id: str | None = None,
) -> dict:
    """Authenticate a user against LDAP directory (multi-tenant or legacy single-tenant)."""
    try:
        import ldap3
        from ldap3.utils.conv import escape_filter_chars
    except ImportError:
        raise BastionError("LDAP_UNAVAILABLE", "ldap3 not installed")

    # An empty password makes an LDAP simple bind "unauthenticated" (RFC 4513
    # 5.1.2): many directories answer success without checking anything.
    if not password or not password.strip() or not username or not username.strip():
        return {"status": "failed", "error": "Invalid LDAP credentials"}

    try:
        # Determine which config to use
        if config_id:
            # Multi-tenant: use specific config
            config = await db.get(LdapDirectoryConfig, config_id)
            if not config:
                return {"status": "failed", "error": "LDAP configuration not found"}
            if not config.enabled:
                return {"status": "failed", "error": "LDAP configuration is disabled"}

            cfg = {
                "host": config.host,
                "port": config.port,
                "use_ssl": config.use_ssl,
                "bind_dn": config.bind_dn,
                "bind_password": None,
                "base_dn": config.base_dn,
                "user_filter": config.user_filter,
            }
            # Decrypt password if present
            if config.encrypted_bind_password:
                cfg["bind_password"] = decrypt_field(config.encrypted_bind_password)
        else:
            # Legacy: use environment config
            cfg = _get_config()

        if not cfg["host"]:
            return {"status": "failed", "error": "LDAP host not configured"}

        # Connect and authenticate
        server = ldap3.Server(cfg["host"], port=cfg["port"], use_ssl=cfg["use_ssl"])
        bind_conn = ldap3.Connection(
            server,
            user=cfg["bind_dn"],
            password=cfg["bind_password"],
            auto_bind=True,
        )

        # Search for user
        bind_conn.search(
            cfg["base_dn"],
            cfg["user_filter"].format(username=escape_filter_chars(username)),
            attributes=["cn", "mail", "uid"],
        )

        if not bind_conn.entries:
            bind_conn.unbind()
            return {"status": "failed", "error": "Invalid LDAP credentials"}

        dn = bind_conn.entries[0].entry_dn
        bind_conn.unbind()

        # Try to authenticate as user
        user_conn = ldap3.Connection(server, user=dn, password=password, auto_bind=True)
        if not user_conn.bound:
            user_conn.unbind()
            return {"status": "failed", "error": "Invalid LDAP credentials"}

        user_conn.unbind()

        return {
            "status": "success",
            "dn": dn,
            "username": username,
            "auth_method": "ldap",
        }

    except ldap3.core.exceptions.LDAPBindError as e:
        logger.warning(f"LDAP bind error for user {username}: {str(e)}")
        return {"status": "failed", "error": "Invalid LDAP credentials"}
    except Exception:
        logger.exception("LDAP authentication error")
        raise BastionError("LDAP_ERROR", "LDAP authentication error")


def get_ldap_config() -> dict:
    """Get global LDAP config (legacy, sans password)."""
    cfg = _get_config()
    return {k: v for k, v in cfg.items() if k != "bind_password"}
