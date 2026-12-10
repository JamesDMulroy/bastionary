"""Social OAuth routes — initiate and callback handlers for all providers.

Each callback:
  1. validates and consumes the CSRF state (also returns any bound PKCE verifier),
  2. invokes the provider-specific service to confirm the user with the IdP
     and find/create the local User row,
  3. runs the unified post-authentication pipeline (lockout, MFA, risk, flows,
     session creation) so social login is never weaker than password login.
"""

from fastapi import APIRouter, Depends, Form, Query, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from config import get_settings
from utils.client_ip import get_client_ip
from utils.errors import BastionError, error_response, success_response
import services.social_auth as social_svc
from services.auth import post_authentication_pipeline

router = APIRouter(prefix="/auth/social", tags=["auth", "social"])


def _build_redirect_uri(provider: str) -> str:
    """Build the OAuth callback URI from settings."""
    settings = get_settings()
    base = settings.app_url.rstrip("/")
    return f"{base}/api/auth/social/{provider}/callback"


def _request_ip(request: Request) -> str | None:
    return get_client_ip(request, default=None) if request else None


def _request_device(request: Request) -> str | None:
    if not request:
        return None
    return request.headers.get("user-agent")


def _serialize_pipeline_result(result: dict) -> dict:
    """Convert a post_authentication_pipeline result to a JSON-safe payload.

    The pipeline returns either an mfa_required dict (already JSON-safe) or a
    session-creation dict containing the SQLAlchemy User instance under "user".
    Callers of social-login expect a plain dict; flatten the User into a
    user_id field plus a small public profile."""
    if result.get("mfa_required"):
        return result
    user = result.get("user")
    out = {k: v for k, v in result.items() if k != "user"}
    if user is not None:
        out["user_id"] = getattr(user, "id", None)
        out["user"] = {
            "id": getattr(user, "id", None),
            "email": getattr(user, "email", None),
            "username": getattr(user, "username", None),
            "display_name": getattr(user, "display_name", None),
            "avatar_url": getattr(user, "avatar_url", None),
            "email_verified": bool(getattr(user, "email_verified", False)),
        }
    return out


async def _complete_social_login(
    db: AsyncSession,
    request: Request,
    provider: str,
    callback_fn,
    code: str,
    state: str | None,
) -> dict:
    """Validate state, run the provider callback, then run the shared
    post-authentication pipeline. Returns a JSON-safe payload."""
    state_data = social_svc.validate_oauth_state(state, expected_provider=provider)
    redirect_uri = _build_redirect_uri(provider)
    user = await callback_fn(db, code, redirect_uri, state_data=state_data)
    pipeline_result = await post_authentication_pipeline(
        db, user,
        ip=_request_ip(request),
        device=_request_device(request),
        login_method=f"social:{provider}",
    )
    return _serialize_pipeline_result(pipeline_result)


# ─── Google ──────────────────────────────────────────────────────────────────

@router.get("/google")
async def google_login():
    redirect_uri = _build_redirect_uri("google")
    url = social_svc.get_google_auth_url(redirect_uri)
    return RedirectResponse(url=url)


@router.get("/google/callback")
async def google_callback(
    request: Request,
    code: str = Query(...),
    state: str = Query(None),
    db: AsyncSession = Depends(get_db),
):
    try:
        result = await _complete_social_login(
            db, request, "google", social_svc.google_callback, code, state,
        )
        return success_response("AUTH.SOCIAL_GOOGLE", result)
    except BastionError as e:
        return error_response("AUTH.SOCIAL_GOOGLE", e.code, e.message)


# ─── GitHub ──────────────────────────────────────────────────────────────────

@router.get("/github")
async def github_login():
    redirect_uri = _build_redirect_uri("github")
    url = social_svc.get_github_auth_url(redirect_uri)
    return RedirectResponse(url=url)


@router.get("/github/callback")
async def github_callback(
    request: Request,
    code: str = Query(...),
    state: str = Query(None),
    db: AsyncSession = Depends(get_db),
):
    try:
        result = await _complete_social_login(
            db, request, "github", social_svc.github_callback, code, state,
        )
        return success_response("AUTH.SOCIAL_GITHUB", result)
    except BastionError as e:
        return error_response("AUTH.SOCIAL_GITHUB", e.code, e.message)


# ─── Discord ─────────────────────────────────────────────────────────────────

@router.get("/discord")
async def discord_login():
    redirect_uri = _build_redirect_uri("discord")
    url = social_svc.get_discord_auth_url(redirect_uri)
    return RedirectResponse(url=url)


@router.get("/discord/callback")
async def discord_callback(
    request: Request,
    code: str = Query(...),
    state: str = Query(None),
    db: AsyncSession = Depends(get_db),
):
    try:
        result = await _complete_social_login(
            db, request, "discord", social_svc.discord_callback, code, state,
        )
        return success_response("AUTH.SOCIAL_DISCORD", result)
    except BastionError as e:
        return error_response("AUTH.SOCIAL_DISCORD", e.code, e.message)


# ─── Twitter/X ───────────────────────────────────────────────────────────────

@router.get("/twitter")
async def twitter_login():
    redirect_uri = _build_redirect_uri("twitter")
    url = social_svc.get_twitter_auth_url(redirect_uri)
    return RedirectResponse(url=url)


@router.get("/twitter/callback")
async def twitter_callback(
    request: Request,
    code: str = Query(...),
    state: str = Query(None),
    db: AsyncSession = Depends(get_db),
):
    try:
        result = await _complete_social_login(
            db, request, "twitter", social_svc.twitter_callback, code, state,
        )
        return success_response("AUTH.SOCIAL_TWITTER", result)
    except BastionError as e:
        return error_response("AUTH.SOCIAL_TWITTER", e.code, e.message)


# ─── LinkedIn ────────────────────────────────────────────────────────────────

@router.get("/linkedin")
async def linkedin_login():
    redirect_uri = _build_redirect_uri("linkedin")
    url = social_svc.get_linkedin_auth_url(redirect_uri)
    return RedirectResponse(url=url)


@router.get("/linkedin/callback")
async def linkedin_callback(
    request: Request,
    code: str = Query(...),
    state: str = Query(None),
    db: AsyncSession = Depends(get_db),
):
    try:
        result = await _complete_social_login(
            db, request, "linkedin", social_svc.linkedin_callback, code, state,
        )
        return success_response("AUTH.SOCIAL_LINKEDIN", result)
    except BastionError as e:
        return error_response("AUTH.SOCIAL_LINKEDIN", e.code, e.message)


# ─── Slack ───────────────────────────────────────────────────────────────────

@router.get("/slack")
async def slack_login():
    redirect_uri = _build_redirect_uri("slack")
    url = social_svc.get_slack_auth_url(redirect_uri)
    return RedirectResponse(url=url)


@router.get("/slack/callback")
async def slack_callback(
    request: Request,
    code: str = Query(...),
    state: str = Query(None),
    db: AsyncSession = Depends(get_db),
):
    try:
        result = await _complete_social_login(
            db, request, "slack", social_svc.slack_callback, code, state,
        )
        return success_response("AUTH.SOCIAL_SLACK", result)
    except BastionError as e:
        return error_response("AUTH.SOCIAL_SLACK", e.code, e.message)


# ─── GitLab ──────────────────────────────────────────────────────────────────

@router.get("/gitlab")
async def gitlab_login():
    redirect_uri = _build_redirect_uri("gitlab")
    url = social_svc.get_gitlab_auth_url(redirect_uri)
    return RedirectResponse(url=url)


@router.get("/gitlab/callback")
async def gitlab_callback(
    request: Request,
    code: str = Query(...),
    state: str = Query(None),
    db: AsyncSession = Depends(get_db),
):
    try:
        result = await _complete_social_login(
            db, request, "gitlab", social_svc.gitlab_callback, code, state,
        )
        return success_response("AUTH.SOCIAL_GITLAB", result)
    except BastionError as e:
        return error_response("AUTH.SOCIAL_GITLAB", e.code, e.message)


# ─── Bitbucket ───────────────────────────────────────────────────────────────

@router.get("/bitbucket")
async def bitbucket_login():
    redirect_uri = _build_redirect_uri("bitbucket")
    url = social_svc.get_bitbucket_auth_url(redirect_uri)
    return RedirectResponse(url=url)


@router.get("/bitbucket/callback")
async def bitbucket_callback(
    request: Request,
    code: str = Query(...),
    state: str = Query(None),
    db: AsyncSession = Depends(get_db),
):
    try:
        result = await _complete_social_login(
            db, request, "bitbucket", social_svc.bitbucket_callback, code, state,
        )
        return success_response("AUTH.SOCIAL_BITBUCKET", result)
    except BastionError as e:
        return error_response("AUTH.SOCIAL_BITBUCKET", e.code, e.message)


# ─── Twitch ──────────────────────────────────────────────────────────────────

@router.get("/twitch")
async def twitch_login():
    redirect_uri = _build_redirect_uri("twitch")
    url = social_svc.get_twitch_auth_url(redirect_uri)
    return RedirectResponse(url=url)


@router.get("/twitch/callback")
async def twitch_callback(
    request: Request,
    code: str = Query(...),
    state: str = Query(None),
    db: AsyncSession = Depends(get_db),
):
    try:
        result = await _complete_social_login(
            db, request, "twitch", social_svc.twitch_callback, code, state,
        )
        return success_response("AUTH.SOCIAL_TWITCH", result)
    except BastionError as e:
        return error_response("AUTH.SOCIAL_TWITCH", e.code, e.message)


# ─── Spotify ─────────────────────────────────────────────────────────────────

@router.get("/spotify")
async def spotify_login():
    redirect_uri = _build_redirect_uri("spotify")
    url = social_svc.get_spotify_auth_url(redirect_uri)
    return RedirectResponse(url=url)


@router.get("/spotify/callback")
async def spotify_callback(
    request: Request,
    code: str = Query(...),
    state: str = Query(None),
    db: AsyncSession = Depends(get_db),
):
    try:
        result = await _complete_social_login(
            db, request, "spotify", social_svc.spotify_callback, code, state,
        )
        return success_response("AUTH.SOCIAL_SPOTIFY", result)
    except BastionError as e:
        return error_response("AUTH.SOCIAL_SPOTIFY", e.code, e.message)


# ─── Amazon ──────────────────────────────────────────────────────────────────

@router.get("/amazon")
async def amazon_login():
    redirect_uri = _build_redirect_uri("amazon")
    url = social_svc.get_amazon_auth_url(redirect_uri)
    return RedirectResponse(url=url)


@router.get("/amazon/callback")
async def amazon_callback(
    request: Request,
    code: str = Query(...),
    state: str = Query(None),
    db: AsyncSession = Depends(get_db),
):
    try:
        result = await _complete_social_login(
            db, request, "amazon", social_svc.amazon_callback, code, state,
        )
        return success_response("AUTH.SOCIAL_AMAZON", result)
    except BastionError as e:
        return error_response("AUTH.SOCIAL_AMAZON", e.code, e.message)


# ─── Salesforce ──────────────────────────────────────────────────────────────

@router.get("/salesforce")
async def salesforce_login():
    redirect_uri = _build_redirect_uri("salesforce")
    url = social_svc.get_salesforce_auth_url(redirect_uri)
    return RedirectResponse(url=url)


@router.get("/salesforce/callback")
async def salesforce_callback(
    request: Request,
    code: str = Query(...),
    state: str = Query(None),
    db: AsyncSession = Depends(get_db),
):
    try:
        result = await _complete_social_login(
            db, request, "salesforce", social_svc.salesforce_callback, code, state,
        )
        return success_response("AUTH.SOCIAL_SALESFORCE", result)
    except BastionError as e:
        return error_response("AUTH.SOCIAL_SALESFORCE", e.code, e.message)


# ─── Yahoo ───────────────────────────────────────────────────────────────────

@router.get("/yahoo")
async def yahoo_login():
    redirect_uri = _build_redirect_uri("yahoo")
    url = social_svc.get_yahoo_auth_url(redirect_uri)
    return RedirectResponse(url=url)


@router.get("/yahoo/callback")
async def yahoo_callback(
    request: Request,
    code: str = Query(...),
    state: str = Query(None),
    db: AsyncSession = Depends(get_db),
):
    try:
        result = await _complete_social_login(
            db, request, "yahoo", social_svc.yahoo_callback, code, state,
        )
        return success_response("AUTH.SOCIAL_YAHOO", result)
    except BastionError as e:
        return error_response("AUTH.SOCIAL_YAHOO", e.code, e.message)


# ─── Auth0 (upstream IdP) ────────────────────────────────────────────────────

@router.get("/auth0")
async def auth0_login():
    redirect_uri = _build_redirect_uri("auth0")
    url = social_svc.get_auth0_auth_url(redirect_uri)
    return RedirectResponse(url=url)


@router.get("/auth0/callback")
async def auth0_callback(
    request: Request,
    code: str = Query(...),
    state: str = Query(None),
    db: AsyncSession = Depends(get_db),
):
    try:
        result = await _complete_social_login(
            db, request, "auth0", social_svc.auth0_callback, code, state,
        )
        return success_response("AUTH.SOCIAL_AUTH0", result)
    except BastionError as e:
        return error_response("AUTH.SOCIAL_AUTH0", e.code, e.message)


# ─── Microsoft (Azure AD v2.0) ───────────────────────────────────────────────

@router.get("/microsoft")
async def microsoft_login():
    redirect_uri = _build_redirect_uri("microsoft")
    url = social_svc.get_microsoft_auth_url(redirect_uri)
    return RedirectResponse(url=url)


@router.get("/microsoft/callback")
async def microsoft_callback(
    request: Request,
    code: str = Query(...),
    state: str = Query(None),
    db: AsyncSession = Depends(get_db),
):
    try:
        result = await _complete_social_login(
            db, request, "microsoft", social_svc.microsoft_callback, code, state,
        )
        return success_response("AUTH.SOCIAL_MICROSOFT", result)
    except BastionError as e:
        return error_response("AUTH.SOCIAL_MICROSOFT", e.code, e.message)


# ─── Facebook ────────────────────────────────────────────────────────────────

@router.get("/facebook")
async def facebook_login():
    redirect_uri = _build_redirect_uri("facebook")
    url = social_svc.get_facebook_auth_url(redirect_uri)
    return RedirectResponse(url=url)


@router.get("/facebook/callback")
async def facebook_callback(
    request: Request,
    code: str = Query(...),
    state: str = Query(None),
    db: AsyncSession = Depends(get_db),
):
    try:
        result = await _complete_social_login(
            db, request, "facebook", social_svc.facebook_callback, code, state,
        )
        return success_response("AUTH.SOCIAL_FACEBOOK", result)
    except BastionError as e:
        return error_response("AUTH.SOCIAL_FACEBOOK", e.code, e.message)


# ─── Apple Sign-in (note: form_post callback, not GET) ───────────────────────

@router.get("/apple")
async def apple_login():
    redirect_uri = _build_redirect_uri("apple")
    url = social_svc.get_apple_auth_url(redirect_uri)
    return RedirectResponse(url=url)


@router.post("/apple/callback")
async def apple_callback(
    request: Request,
    code: str = Form(...),
    state: str = Form(None),
    # Apple POSTs `user` as a JSON string ONLY on first consent. Subsequent
    # logins omit it. We accept it as Form to match Apple's body shape.
    user: str | None = Form(None),
    db: AsyncSession = Depends(get_db),
):
    user_payload: dict | None = None
    if user:
        try:
            import json as _json
            user_payload = _json.loads(user)
        except (ValueError, TypeError):
            user_payload = None
    try:
        async def _wrapped(db_, code_, redirect_uri_, state_data_):
            return await social_svc.apple_callback(
                db_, code_, redirect_uri_, state_data_, user_payload=user_payload,
            )
        result = await _complete_social_login(
            db, request, "apple", _wrapped, code, state,
        )
        return success_response("AUTH.SOCIAL_APPLE", result)
    except BastionError as e:
        return error_response("AUTH.SOCIAL_APPLE", e.code, e.message)
