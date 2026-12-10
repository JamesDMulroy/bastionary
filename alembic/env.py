import sys
import os
from logging.config import fileConfig
from sqlalchemy import inspect, text
from sqlalchemy import pool
from sqlalchemy.ext.asyncio import create_async_engine
from alembic import context
from alembic.script import ScriptDirectory

# Add parent dir to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import get_settings
from database import Base
# Import all models so they register with Base.metadata
import models  # noqa: F401
# Three models live in service modules (not the models/ package); import them so
# autogenerate + target_metadata see them (B5 — matches database.init_db).
from services import config_audit, token_rotation, username_cooldown  # noqa: F401,E402

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata
settings = get_settings()
script = ScriptDirectory.from_config(config)


def _is_empty_database(connection) -> bool:
    tables = set(inspect(connection).get_table_names())
    return not tables or tables == {"alembic_version"}


def run_migrations_offline() -> None:
    url = settings.database_url
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={'paramstyle': 'named'},
    )
    with context.begin_transaction():
        context.run_migrations()

def do_run_migrations(connection):
    context.configure(connection=connection, target_metadata=target_metadata)
    if _is_empty_database(connection):
        target_metadata.create_all(connection)
        context.get_context()._ensure_version_table()
        for head in script.get_heads():
            connection.execute(
                text("INSERT INTO alembic_version (version_num) VALUES (:version_num)"),
                {"version_num": head},
            )
        connection.commit()
        return
    with context.begin_transaction():
        context.run_migrations()

async def run_async_migrations() -> None:
    connectable = create_async_engine(settings.database_url, poolclass=pool.NullPool)
    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)
    await connectable.dispose()

def run_migrations_online() -> None:
    import asyncio
    asyncio.run(run_async_migrations())

if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
