"""A successful logout must be visible to an independent database reader.
covers: BAS-001
"""
from types import SimpleNamespace
import importlib

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker,create_async_engine

import models  # Register relationship targets without opening an application DB.
from database import Base
from models.user import User,Session
from utils.security import hash_token
import services.auth as auth_service
import routers.keep_integration as keep_integration


@pytest.mark.asyncio
@pytest.mark.parametrize('module_name',['routers.auth','app.routers.auth'])
async def test_logout_success_is_already_committed_for_next_request(tmp_path,monkeypatch,module_name):
    # covers: BAS-001
    router=importlib.import_module(module_name)
    engine=create_async_engine('sqlite+aiosqlite:///'+str(tmp_path/'logout-boundary.sqlite'))
    sessions=async_sessionmaker(engine,expire_on_commit=False)
    uid='synthetic-logout-user';sid='synthetic-logout-session';refresh='synthetic-refresh-token'

    # covers: BAS-001
    async def no_hook(*args,**kwargs):return None

    monkeypatch.setattr(auth_service,'_run_hooks',no_hook)
    monkeypatch.setattr(router,'log_command',no_hook)
    monkeypatch.setattr(keep_integration,'publish_session_revoked',no_hook)
    try:
        async with engine.begin() as connection:
            await connection.run_sync(lambda c:Base.metadata.create_all(c,tables=[User.__table__,Session.__table__]))
            await connection.execute(User.__table__.insert().values(id=uid,email='synthetic@example.invalid',username=uid,password_hash='!',is_active=True))
            from datetime import datetime,timedelta,timezone
            await connection.execute(Session.__table__.insert().values(id=sid,user_id=uid,refresh_token_hash=hash_token(refresh),expires_at=datetime.now(timezone.utc).replace(tzinfo=None)+timedelta(days=1),revoked=False))
        async with sessions() as request_session:
            result=await router.logout(body=router.LogoutParams(refresh_token=refresh),request=None,user=SimpleNamespace(id=uid),db=request_session)
            assert result['data']['logged_out'] is True
            # This is a different connection/transaction, like the next HTTP
            # request. Teardown of the logout dependency has not run yet.
            async with engine.connect() as observer:
                revoked=(await observer.execute(select(Session.__table__.c.revoked).where(Session.__table__.c.id==sid))).scalar_one()
            assert revoked is True,'Logout returned success while revocation was still invisible to another request'
            await request_session.rollback()
    finally:
        await engine.dispose()
