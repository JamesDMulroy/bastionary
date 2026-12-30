from sqlalchemy import event
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from config import get_settings


class Base(DeclarativeBase):
    pass


settings = get_settings()

# covers: BAS-035
def create_database_engine(database_url: str, *, echo: bool = False):
    """Keep nested SQLite savepoints inside the caller's real transaction."""
    sqlite = make_url(database_url).get_backend_name() == "sqlite"
    created = create_async_engine(
        database_url,
        echo=echo,
        connect_args={"timeout": 30} if sqlite else {},
    )
    if sqlite:
        # SQLAlchemy's documented cross-version aiosqlite transaction control:
        # https://docs.sqlalchemy.org/en/20/dialects/sqlite.html
        @event.listens_for(created.sync_engine, "connect")
        # covers: BAS-035
        def _set_sqlite_transaction_mode(dbapi_conn, _):
            dbapi_conn.isolation_level = None
            cursor = dbapi_conn.cursor()
            try:
                cursor.execute("PRAGMA journal_mode=WAL")
                cursor.execute("PRAGMA busy_timeout=5000")
            finally:
                cursor.close()

        # The transaction opens at its first write, with BEGIN IMMEDIATE, so it
        # takes the write lock (waiting up to busy_timeout) before it has read
        # anything. A deferred BEGIN that reads first and then writes fails at
        # once with "database is locked" whenever another request wrote in
        # between, which broke sign-in when two page requests overlapped.
        # Reads before the first write run on their own, like PostgreSQL's
        # default READ COMMITTED. Savepoints still open inside a real
        # transaction (BAS-035).
        @event.listens_for(created.sync_engine, "begin")
        # covers: BAS-035
        def _begin_sqlite_transaction(connection):
            connection.info["sqlite_tx_open"] = False

        @event.listens_for(created.sync_engine, "before_cursor_execute")
        def _open_sqlite_transaction_on_write(connection, cursor, statement, *_):
            if connection.info.get("sqlite_tx_open", True):
                return
            if statement.lstrip()[:9].upper().startswith(_SQLITE_WRITE_PREFIXES):
                cursor.execute("BEGIN IMMEDIATE")
                connection.info["sqlite_tx_open"] = True
    return created


_SQLITE_WRITE_PREFIXES = ("INSERT", "UPDATE", "DELETE", "REPLACE", "SAVEPOINT",
                          "CREATE", "DROP", "ALTER", "WITH")


engine = create_database_engine(settings.database_url, echo=settings.sql_echo)
async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

from tenancy import install_tenancy_guard

install_tenancy_guard()


async def get_db() -> AsyncSession:
    async with async_session() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


# Every module outside the models/ package that defines a table. Both
# init_db() and the Alembic env import these through register_models(), so
# Base.metadata is complete before create_all. A fresh install bootstraps its
# schema with create_all and stamps the migration heads, so a table missing
# from this list is never created anywhere (that broke sign-in: the pre-login
# hook lookup hit a missing auth_hooks table). tests/auto/test_model_registry.py
# fails if a module defines a table that is not listed here.
TABLE_MODULES = (
    "authz_engine.persistence",
    "services.agent_auth",
    "services.anomaly_detection",
    "services.auth_hooks",
    "services.branding",
    "services.config_audit",
    "services.custom_claims",
    "services.dpop_tokens",
    "services.impersonation",
    "services.managed_login",
    "services.mcp_auth",
    "services.password_expiry",
    "services.policy_engine",
    "services.sms_auth",
    "services.token_rotation",
    "services.trusted_devices",
    "services.user_metadata",
    "services.username_cooldown",
    "services.webauthn_challenges",
)


def register_models():
    """Import every table-defining module so Base.metadata holds all tables."""
    import importlib

    import models  # noqa: F401

    for name in TABLE_MODULES:
        importlib.import_module(name)
    return Base.metadata


async def init_db():
    register_models()

    # create_all is for dev/SQLite ONLY. On production Postgres the schema is
    # owned by the 16 Alembic migrations; running create_all there silently
    # creates tables out-of-band and masks pending/failed migrations. Guard on
    # the DB dialect (same signal used for the SQLite WAL pragmas above) so prod
    # relies on `alembic upgrade head` while dev SQLite still auto-bootstraps.
    if "sqlite" not in settings.database_url:
        return
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
