"""Managed login pages for tenant applications."""

from __future__ import annotations

import html as _html

from database import get_db
from fastapi import APIRouter, Depends, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from services import auth as auth_svc
from services import managed_login as managed_login_svc
from sqlalchemy.ext.asyncio import AsyncSession
from utils.errors import BastionError, ValidationError

router = APIRouter(tags=["managed-login"])


@router.get("/app/{slug}/login", response_class=HTMLResponse)
async def get_login_page(
    slug: str,
    redirect_uri: str = "",
    state: str = "",
    db: AsyncSession = Depends(get_db),
):
    try:
        page, app = await managed_login_svc.get_or_create_page_by_slug(db, slug)
        html = managed_login_svc.render_login_html(app, page, redirect_uri=redirect_uri, state=state)
        return HTMLResponse(html, headers={"Content-Security-Policy": managed_login_svc.login_csp(html)})
    except BastionError as e:
        return HTMLResponse(status_code=404, content=f"<h1>{_html.escape(str(e.message))}</h1>")


@router.post("/app/{slug}/login", response_class=HTMLResponse)
async def post_login_page(
    slug: str,
    email: str = Form(...),
    password: str = Form(...),
    redirect_uri: str = Form(default=""),
    state: str = Form(default=""),
    db: AsyncSession = Depends(get_db),
):
    try:
        page, app = await managed_login_svc.get_or_create_page_by_slug(db, slug)
        validated_redirect = managed_login_svc.validate_redirect_uri(app, redirect_uri)
        result = await auth_svc.login(db, email=email, password=password)
        if result.get("mfa_required"):
            raise ValidationError("MFA challenge required for this account; hosted step-up UI is not yet available on managed login pages.")
        access_token = result["access_token"]
        if validated_redirect:
            destination = managed_login_svc.append_redirect_params(
                validated_redirect,
                {"token": access_token, "state": state} if state else {"token": access_token},
            )
            return RedirectResponse(destination, status_code=302)
        return HTMLResponse(
            "<pre>" + access_token + "</pre>",
            status_code=200,
        )
    except BastionError as e:
        try:
            page, app = await managed_login_svc.get_or_create_page_by_slug(db, slug)
            html = managed_login_svc.render_login_html(app, page, redirect_uri=redirect_uri, state=state, error=e.message)
            return HTMLResponse(
                html, status_code=400, headers={"Content-Security-Policy": managed_login_svc.login_csp(html)}
            )
        except BastionError:
            return HTMLResponse(status_code=404, content=f"<h1>{_html.escape(str(e.message))}</h1>")
