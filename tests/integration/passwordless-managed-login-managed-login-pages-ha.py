import pytest
from app import services, routers, db
from app.models import ManagedLoginPage

async def test_managed_login_success(db_session):
    login_page = routers.ManagedLoginPage(ManagedLoginPage())
    login_page.enable_passkey = True
    login_page.enable_email_otp = True
    login_page.enable_magic_link = True
    resp = await db_session.get('/login')
    assert resp.status == 200
    login_form = await login_page.render()
    data = {
        'email': 'test@example.com',
        'passkey': 'test_passkey',
        'magic_link': 'test_magic_link'
    }
    resp = await login_page.post('/', data=data)
    assert resp.status == 200

async def test_managed_login_failure(db_session):
    login_page = routers.ManagedLoginPage(ManagedLoginPage())
    login_page.enable_passkey = True
    login_page.enable_email_otp = True
    login_page.enable_magic_link = False
    resp = await db_session.get('/login')
    assert resp.status == 200
    login_form = await login_page.render()
    data = {
        'email': 'test@example.com',
        'passkey': 'test_passkey',
        'magic_link': 'test_magic_link'
    }
    resp = await login_page.post('/', data=data)
    assert resp.status == 400
