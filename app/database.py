from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy import event
from sqlalchemy.engine import make_url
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

        @event.listens_for(created.sync_engine, "begin")
        # covers: BAS-035
        def _begin_sqlite_transaction(connection):
            connection.exec_driver_sql("BEGIN")
    return created


engine = create_database_engine(settings.database_url, echo=settings.debug)
async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

from tenancy import install_tenancy_guard  # noqa: E402

install_tenancy_guard()


async def get_db() -> AsyncSession:
    async with async_session() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


async def init_db():
    # Import the models package so EVERY registered model is in Base.metadata
    # before create_all. Some models were previously only imported lazily inside
    # command handlers, leaving their tables uncreated until first use (which then
    # errored with "no such table"). Importing the package here keeps create_all
    # complete and future-proof.
    import models  # noqa: F401
    # Three models are defined inside SERVICE modules (not the models/ package) and
    # were only imported lazily inside command handlers, so their tables were never
    # created by create_all and no migration covered them (B5 class). Import them
    # here so create_all is complete: RefreshTokenRecord (token rotation/reuse),
    # ConfigAuditLog, UsernameChangeLog.
    from services import config_audit, token_rotation, username_cooldown  # noqa: F401

    # create_all is for dev/SQLite ONLY. On production Postgres the schema is
    # owned by the 16 Alembic migrations; running create_all there silently
    # creates tables out-of-band and masks pending/failed migrations. Guard on
    # the DB dialect (same signal used for the SQLite WAL pragmas above) so prod
    # relies on `alembic upgrade head` while dev SQLite still auto-bootstraps.
    if "sqlite" not in settings.database_url:
        return
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
