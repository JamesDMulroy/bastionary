"""Social login service — Google, GitHub, and many more OAuth2 flows.

Security posture:
  • CSRF state is stored server-side and consumed once.
  • PKCE (S256) is generated per-request for providers that support it
    (currently Twitter/X). The verifier is bound to the state token.
  • _find_or_create_oauth_user REQUIRES email_verified=True from the provider
    before linking by email match. Unverified-email providers (Twitter, Twitch,
    Discord-without-email_verified, etc.) cannot take over an existing
    Bastionary account by claiming the same email.
  • Callbacks return the User. The router invokes
    services.auth.post_authentication_pipeline(...) so that MFA, lockout,
    risk scoring, flows, and Session row creation all apply uniformly.
"""

import base64
import hashlib
import secrets
import time
import asyncio
import hmac
from jwt import PyJWKClient, PyJWTError

import aiohttp
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from models.user import User
from utils.security import hash_password
from config import get_settings
from utils.errors import AuthError

# In-memory OAuth state store: {state_token: {"expires_at": epoch, "verifier": str | None, "provider": str | None}}
# States expire after 10 minutes to prevent replay attacks. The PKCE
# code_verifier is bound to the state so the callback can complete the
# token exchange without trusting client-side storage.
_OAUTH_STATE_TTL = 600
_pending_states: dict[str, dict] = {}

# covers: BAS-001
# Upstream PyJWT defaults supply the JWKS cache lifespan and network timeout;
# no per-key LRU cap is enabled. Unknown rotated keys refresh immediately.
# https://pyjwt.readthedocs.io/en/latest/api.html#jwt.PyJWKClient
_APPLE_JWKS = PyJWKClient("https://appleid.apple.com/auth/keys", cooldown_duration=0)


def _create_state(provider: str | None = None, verifier: str | None = None,
                  nonce: str | None = None) -> str:
    """Generate and store a CSRF state token, optionally with a PKCE verifier."""
    now = time.monotonic()
    expired = [k for k, v in _pending_states.items() if v.get("expires_at", 0) < now]
    for k in expired:
        del _pending_states[k]
    state = secrets.token_urlsafe(32)
    _pending_states[state] = {
        "expires_at": now + _OAUTH_STATE_TTL,
        "verifier": verifier,
        "provider": provider,
    }
    if nonce is not None:
        _pending_states[state]["nonce"] = nonce  # covers: BAS-001
    return state


def _generate_pkce_pair() -> tuple[str, str]:
    """Return (code_verifier, code_challenge) for PKCE S256.

    code_verifier: 43–128 chars of unreserved URL-safe characters per RFC 7636.
    secrets.token_urlsafe(64) yields ~86 chars; well within bounds.
    """
    code_verifier = secrets.token_urlsafe(64)
    code_challenge = base64.urlsafe_b64encode(
        hashlib.sha256(code_verifier.encode("ascii")).digest()
    ).rstrip(b"=").decode("ascii")
    return code_verifier, code_challenge


def validate_oauth_state(state: str | None, expected_provider: str | None = None) -> dict:
    # covers: BAS-001
    """Validate and consume a CSRF state token. Returns the stored state data
    (including any PKCE verifier). Raises AuthError on failure.

    When ``expected_provider`` is given, the state must have been minted for that
    same provider (F9): a state issued during provider A's flow must not be
    replayable on provider B's callback (login-confusion / CSRF)."""
    if not state:
        raise AuthError("Missing OAuth state parameter")
    data = _pending_states.pop(state, None)
    if data is None:
        raise AuthError("Invalid OAuth state parameter")
    if time.monotonic() > data.get("expires_at", 0):
        raise AuthError("OAuth state expired")
    if expected_provider is not None and data.get("provider") != expected_provider:
        raise AuthError("OAuth state does not match the callback provider")
    return data


def _decode_id_token_claims(id_token: str | None) -> dict:
    """Best-effort decode of an OIDC id_token without signature verification.

    Used ONLY to read non-security-critical claims (display name, picture).
    For email_verified we still trust this because the id_token is fetched
    over TLS directly from the provider's token endpoint and we never accept
    one supplied by the user. We do not use this for authorization decisions
    beyond extracting email_verified for the takeover-prevention check.
    """
    if not id_token:
        return {}
    try:
        parts = id_token.split(".")
        if len(parts) != 3:
            return {}
        payload = parts[1]
        # base64url decode with padding
        padding = "=" * (-len(payload) % 4)
        return _json_loads(base64.urlsafe_b64decode(payload + padding))
    except Exception:
        return {}


def _json_loads(blob: bytes | str) -> dict:
    import json
    if isinstance(blob, bytes):
        blob = blob.decode("utf-8", errors="replace")
    try:
        out = json.loads(blob)
        return out if isinstance(out, dict) else {}
    except Exception:
        return {}


# ─── Google OIDC ─────────────────────────────────────────────────────────────

def get_google_auth_url(redirect_uri: str) -> str:
    """Build Google OAuth2 authorization URL."""
    settings = get_settings()
    state = _create_state(provider="google")
    params = (
        f"response_type=code"
        f"&client_id={settings.google_client_id}"
        f"&redirect_uri={redirect_uri}"
        f"&scope=openid%20email%20profile"
        f"&state={state}"
        f"&access_type=offline"
    )
    return f"https://accounts.google.com/o/oauth2/auth?{params}"


async def google_callback(db: AsyncSession, code: str, redirect_uri: str,
                          state_data: dict | None = None) -> User:
    """Exchange Google auth code for tokens and find/create user. Returns User."""
    settings = get_settings()
    async with aiohttp.ClientSession() as session:
        async with session.post(
            "https://oauth2.googleapis.com/token",
            data={
                "code": code,
                "client_id": settings.google_client_id,
                "client_secret": settings.google_client_secret,
                "redirect_uri": redirect_uri,
                "grant_type": "authorization_code",
            },
        ) as resp:
            if resp.status != 200:
                raise AuthError("Failed to exchange Google auth code")
            token_data = await resp.json()

        async with session.get(
            "https://www.googleapis.com/oauth2/v2/userinfo",
            headers={"Authorization": f"Bearer {token_data['access_token']}"},
        ) as resp:
            if resp.status != 200:
                raise AuthError("Failed to get Google user info")
            info = await resp.json()

    # email_verified comes from the OIDC id_token claim (preferred) or the
    # userinfo `verified_email` field (legacy v2 endpoint). Default False if
    # neither says yes.
    id_claims = _decode_id_token_claims(token_data.get("id_token"))
    email_verified = bool(
        id_claims.get("email_verified")
        if "email_verified" in id_claims
        else info.get("verified_email")
    )

    return await _find_or_create_oauth_user(
        db,
        email=info["email"],
        email_verified=email_verified,
        display_name=info.get("name", info["email"].split("@")[0]),
        provider="google",
        provider_id=str(info["id"]),
        avatar_url=info.get("picture"),
        extra_profile={
            "given_name": info.get("given_name"),
            "family_name": info.get("family_name"),
            "locale": info.get("locale"),
            "hosted_domain": info.get("hd"),
        },
    )


# ─── GitHub ──────────────────────────────────────────────────────────────────

def get_github_auth_url(redirect_uri: str) -> str:
    """Build GitHub OAuth2 authorization URL."""
    settings = get_settings()
    state = _create_state(provider="github")
    return (
        f"https://github.com/login/oauth/authorize"
        f"?client_id={settings.github_client_id}"
        f"&redirect_uri={redirect_uri}"
        f"&scope=user:email"
        f"&state={state}"
    )


async def github_callback(db: AsyncSession, code: str, redirect_uri: str,
                          state_data: dict | None = None) -> User:
    """Exchange GitHub auth code for tokens and find/create user. Returns User."""
    settings = get_settings()
    async with aiohttp.ClientSession() as session:
        async with session.post(
            "https://github.com/login/oauth/access_token",
            headers={"Accept": "application/json"},
            data={
                "client_id": settings.github_client_id,
                "client_secret": settings.github_client_secret,
                "code": code,
                "redirect_uri": redirect_uri,
            },
        ) as resp:
            if resp.status != 200:
                raise AuthError("Failed to exchange GitHub auth code")
            token_data = await resp.json()
            if "error" in token_data:
                raise AuthError(f"GitHub OAuth error: {token_data['error']}")

        access_token = token_data["access_token"]
        auth_headers = {"Authorization": f"token {access_token}", "Accept": "application/json"}

        async with session.get("https://api.github.com/user", headers=auth_headers) as resp:
            if resp.status != 200:
                raise AuthError("Failed to get GitHub user info")
            info = await resp.json()

        # Always pull /user/emails — only there can we observe the per-address
        # `verified` boolean. The profile `email` field doesn't expose it.
        email: str | None = None
        email_verified = False
        async with session.get("https://api.github.com/user/emails", headers=auth_headers) as resp:
            if resp.status == 200:
                emails = await resp.json()
                # Pick primary, fallback to first verified, fallback to first.
                primary = next((e for e in emails if e.get("primary")), None)
                if primary:
                    email = primary.get("email")
                    email_verified = bool(primary.get("verified"))
                else:
                    first_verified = next((e for e in emails if e.get("verified")), None)
                    if first_verified:
                        email = first_verified.get("email")
                        email_verified = True
                    elif emails:
                        email = emails[0].get("email")
                        email_verified = bool(emails[0].get("verified"))

        # Fallback to profile email (always treated as unverified — GitHub
        # doesn't expose verification status on this field).
        if not email:
            email = info.get("email")
            email_verified = False

        if not email:
            raise AuthError("Could not retrieve email from GitHub account")

    return await _find_or_create_oauth_user(
        db,
        email=email,
        email_verified=email_verified,
        display_name=info.get("name") or info.get("login", ""),
        provider="github",
        provider_id=str(info["id"]),
        avatar_url=info.get("avatar_url"),
        extra_profile={
            "login": info.get("login"),
            "html_url": info.get("html_url"),
            "company": info.get("company"),
            "blog": info.get("blog"),
            "location": info.get("location"),
            "bio": info.get("bio"),
            "public_repos": info.get("public_repos"),
            "followers": info.get("followers"),
        },
    )


# ─── Core: account lookup / creation with takeover protection ────────────────

async def _find_or_create_oauth_user(
    db: AsyncSession,
    email: str,
    email_verified: bool,
    display_name: str,
    provider: str,
    provider_id: str,
    avatar_url: str | None = None,
    extra_profile: dict | None = None,
) -> User:
    """Find existing user by (provider, provider_id) or by verified email,
    or create a new account.

    Takeover prevention:
      • If a user exists with the given email but the OAuth provider did NOT
        verify the email, we REFUSE to silently link the OAuth identity to
        that existing account. The attacker scenario is: attacker registers
        victim@example.com on a provider that doesn't verify emails (Twitter,
        Twitch, etc.) and uses social login to take over the victim's
        Bastionary account. Refusing the link defeats this.
      • If the provider DID verify the email, linking is safe.
      • Lookup by (oauth_provider, oauth_id) is always safe — the provider
        proved the user controls that account at the provider, regardless of
        email verification.
    """
    # First: exact match on provider + provider_id (always safe).
    result = await db.execute(
        select(User).where(
            User.oauth_provider == provider,
            User.oauth_id == provider_id,
        )
    )
    user = result.scalar_one_or_none()
    if user:
        if avatar_url and not user.avatar_url:
            user.avatar_url = avatar_url
        await db.flush()
        return user

    # Second: match by email — but ONLY if the provider verified it. Otherwise
    # treat as a new account (creation will fail on the unique-email constraint
    # and surface a clear error to the user, who can then sign in with their
    # password and link the provider explicitly via account settings).
    result = await db.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()

    if user:
        if not email_verified:
            raise AuthError(
                f"The {provider} account did not verify the email address "
                f"'{email}'. To link {provider} to your existing Bastionary "
                f"account, sign in with your password and add {provider} from "
                f"the account settings page."
            )
        # Link only if no provider is set yet, or if same provider.
        existing_provider = getattr(user, "oauth_provider", None)
        if existing_provider and existing_provider != provider:
            raise AuthError(
                f"This email is already linked to {existing_provider}. "
                f"Sign in with {existing_provider}, or unlink it from your "
                f"account settings before linking {provider}."
            )
        if not existing_provider:
            user.oauth_provider = provider
            user.oauth_id = provider_id
        if avatar_url and not user.avatar_url:
            user.avatar_url = avatar_url
        # Phase 5: enrich profile metadata namespaced per provider so multiple
        # OAuth links can each contribute their own data without clobbering.
        if extra_profile:
            existing_meta = dict(user.metadata_json or {})
            social_bucket = dict(existing_meta.get("social_profiles") or {})
            social_bucket[provider] = extra_profile
            existing_meta["social_profiles"] = social_bucket
            user.metadata_json = existing_meta
        await db.flush()
        return user

    # Third: create a new account. Mark email_verified on the new User row
    # only if the provider verified it.
    random_pw = secrets.token_urlsafe(32)
    initial_metadata: dict | None = None
    if extra_profile:
        initial_metadata = {"social_profiles": {provider: extra_profile}}
    user = User(
        email=email,
        username=email.split("@")[0] + secrets.token_hex(4),
        password_hash=hash_password(random_pw),
        display_name=display_name,
        avatar_url=avatar_url or "",
        is_active=True,
        oauth_provider=provider,
        oauth_id=provider_id,
        email_verified=bool(email_verified),
        metadata_json=initial_metadata,
    )
    db.add(user)
    await db.flush()
    await db.refresh(user)
    return user


# ─── Discord ─────────────────────────────────────────────────────────────────

def get_discord_auth_url(redirect_uri: str) -> str:
    """Build Discord OAuth2 authorization URL."""
    settings = get_settings()
    state = _create_state(provider="discord")
    return (
        f"https://discord.com/api/oauth2/authorize"
        f"?response_type=code"
        f"&client_id={settings.discord_client_id}"
        f"&redirect_uri={redirect_uri}"
        f"&scope=identify%20email"
        f"&state={state}"
    )


async def discord_callback(db: AsyncSession, code: str, redirect_uri: str,
                           state_data: dict | None = None) -> User:
    """Exchange Discord auth code for tokens and find/create user. Returns User."""
    settings = get_settings()
    async with aiohttp.ClientSession() as session:
        async with session.post(
            "https://discord.com/api/oauth2/token",
            data={
                "client_id": settings.discord_client_id,
                "client_secret": settings.discord_client_secret,
                "grant_type": "authorization_code",
                "code": code,
                "redirect_uri": redirect_uri,
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        ) as resp:
            if resp.status != 200:
                raise AuthError("Failed to exchange Discord auth code")
            token_data = await resp.json()

        async with session.get(
            "https://discord.com/api/users/@me",
            headers={"Authorization": f"Bearer {token_data['access_token']}"},
        ) as resp:
            if resp.status != 200:
                raise AuthError("Failed to get Discord user info")
            info = await resp.json()

    email = info.get("email")
    if not email:
        raise AuthError("Discord account has no email")

    # Discord's `verified` field means "Discord account is verified" (the
    # account exists in good standing) — NOT that the email address has been
    # verified for ownership. There is no separate per-email verification on
    # Discord. Treat as unverified for the takeover-protection check.
    email_verified = False

    avatar_url = None
    if info.get("avatar"):
        avatar_url = f"https://cdn.discordapp.com/avatars/{info['id']}/{info['avatar']}.png"

    return await _find_or_create_oauth_user(
        db, email=email, email_verified=email_verified,
        display_name=info.get("global_name") or info.get("username", ""),
        provider="discord", provider_id=str(info["id"]),
        avatar_url=avatar_url,
        extra_profile={
            "username": info.get("username"),
            "discriminator": info.get("discriminator"),
            "global_name": info.get("global_name"),
            "locale": info.get("locale"),
            "premium_type": info.get("premium_type"),
            "verified": info.get("verified"),
        },
    )


# ─── Twitter/X (with real PKCE) ──────────────────────────────────────────────

def get_twitter_auth_url(redirect_uri: str) -> str:
    """Build Twitter/X OAuth2 authorization URL with PKCE S256."""
    settings = get_settings()
    code_verifier, code_challenge = _generate_pkce_pair()
    state = _create_state(provider="twitter", verifier=code_verifier)
    return (
        f"https://twitter.com/i/oauth2/authorize"
        f"?response_type=code"
        f"&client_id={settings.twitter_client_id}"
        f"&redirect_uri={redirect_uri}"
        f"&scope=users.read%20tweet.read"
        f"&state={state}"
        f"&code_challenge={code_challenge}"
        f"&code_challenge_method=S256"
    )


async def twitter_callback(db: AsyncSession, code: str, redirect_uri: str,
                           state_data: dict | None = None) -> User:
    """Exchange Twitter/X auth code for tokens using the PKCE verifier bound
    to this OAuth state. Returns User."""
    settings = get_settings()
    code_verifier = (state_data or {}).get("verifier")
    if not code_verifier:
        raise AuthError("Twitter OAuth state is missing PKCE verifier")

    credentials = base64.b64encode(
        f"{settings.twitter_client_id}:{settings.twitter_client_secret}".encode()
    ).decode()
    async with aiohttp.ClientSession() as session:
        async with session.post(
            "https://api.twitter.com/2/oauth2/token",
            data={
                "grant_type": "authorization_code",
                "code": code,
                "redirect_uri": redirect_uri,
                "code_verifier": code_verifier,
            },
            headers={
                "Authorization": f"Basic {credentials}",
                "Content-Type": "application/x-www-form-urlencoded",
            },
        ) as resp:
            if resp.status != 200:
                raise AuthError("Failed to exchange Twitter auth code")
            token_data = await resp.json()

        async with session.get(
            "https://api.twitter.com/2/users/me?user.fields=profile_image_url",
            headers={"Authorization": f"Bearer {token_data['access_token']}"},
        ) as resp:
            if resp.status != 200:
                raise AuthError("Failed to get Twitter user info")
            data = await resp.json()
            info = data.get("data", {})

    # Twitter does not expose email verification on the v2 users endpoint and
    # the elevated email scope is gated by approval. Use a placeholder email
    # tied to the Twitter username and treat as unverified.
    email = f"{info.get('username', 'unknown')}@twitter.placeholder"
    email_verified = False

    return await _find_or_create_oauth_user(
        db, email=email, email_verified=email_verified,
        display_name=info.get("name", info.get("username", "")),
        provider="twitter", provider_id=str(info["id"]),
        avatar_url=info.get("profile_image_url"),
        extra_profile={
            "username": info.get("username"),
            "verified": info.get("verified"),
            "verified_type": info.get("verified_type"),
            "description": info.get("description"),
        },
    )


# ─── LinkedIn ────────────────────────────────────────────────────────────────

def get_linkedin_auth_url(redirect_uri: str) -> str:
    """Build LinkedIn OAuth2 authorization URL."""
    settings = get_settings()
    state = _create_state(provider="linkedin")
    return (
        f"https://www.linkedin.com/oauth/v2/authorization"
        f"?response_type=code"
        f"&client_id={settings.linkedin_client_id}"
        f"&redirect_uri={redirect_uri}"
        f"&scope=openid%20profile%20email"
        f"&state={state}"
    )


async def linkedin_callback(db: AsyncSession, code: str, redirect_uri: str,
                            state_data: dict | None = None) -> User:
    """Exchange LinkedIn auth code for tokens and find/create user. Returns User."""
    settings = get_settings()
    async with aiohttp.ClientSession() as session:
        async with session.post(
            "https://www.linkedin.com/oauth/v2/accessToken",
            data={
                "grant_type": "authorization_code",
                "code": code,
                "redirect_uri": redirect_uri,
                "client_id": settings.linkedin_client_id,
                "client_secret": settings.linkedin_client_secret,
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        ) as resp:
            if resp.status != 200:
                raise AuthError("Failed to exchange LinkedIn auth code")
            token_data = await resp.json()

        async with session.get(
            "https://api.linkedin.com/v2/userinfo",
            headers={"Authorization": f"Bearer {token_data['access_token']}"},
        ) as resp:
            if resp.status != 200:
                raise AuthError("Failed to get LinkedIn user info")
            info = await resp.json()

    email = info.get("email")
    if not email:
        raise AuthError("LinkedIn account has no email")

    # LinkedIn's OIDC userinfo exposes `email_verified` as a boolean.
    email_verified = bool(info.get("email_verified", False))

    return await _find_or_create_oauth_user(
        db, email=email, email_verified=email_verified,
        display_name=info.get("name", ""),
        provider="linkedin", provider_id=str(info.get("sub", "")),
        avatar_url=info.get("picture"),
        extra_profile={
            "given_name": info.get("given_name"),
            "family_name": info.get("family_name"),
            "locale": info.get("locale"),
            "headline": info.get("headline"),
        },
    )


# ─── Slack ───────────────────────────────────────────────────────────────────

def get_slack_auth_url(redirect_uri: str) -> str:
    """Build Slack OAuth2 authorization URL."""
    settings = get_settings()
    state = _create_state(provider="slack")
    return (
        f"https://slack.com/oauth/v2/authorize"
        f"?client_id={settings.slack_client_id}"
        f"&redirect_uri={redirect_uri}"
        f"&scope=openid%20email%20profile"
        f"&state={state}"
    )


async def slack_callback(db: AsyncSession, code: str, redirect_uri: str,
                         state_data: dict | None = None) -> User:
    """Exchange Slack auth code for tokens and find/create user. Returns User."""
    settings = get_settings()
    async with aiohttp.ClientSession() as session:
        async with session.post(
            "https://slack.com/api/openid.connect.token",
            data={
                "client_id": settings.slack_client_id,
                "client_secret": settings.slack_client_secret,
                "code": code,
                "redirect_uri": redirect_uri,
            },
        ) as resp:
            if resp.status != 200:
                raise AuthError("Failed to exchange Slack auth code")
            token_data = await resp.json()
            if not token_data.get("ok"):
                raise AuthError(f"Slack OAuth error: {token_data.get('error')}")

        async with session.get(
            "https://slack.com/api/openid.connect.userInfo",
            headers={"Authorization": f"Bearer {token_data['access_token']}"},
        ) as resp:
            if resp.status != 200:
                raise AuthError("Failed to get Slack user info")
            info = await resp.json()

    email = info.get("email")
    if not email:
        raise AuthError("Slack account has no email")

    # Slack's OIDC userinfo includes `email_verified` (boolean).
    email_verified = bool(info.get("email_verified", False))

    return await _find_or_create_oauth_user(
        db, email=email, email_verified=email_verified,
        display_name=info.get("name", ""),
        provider="slack", provider_id=str(info.get("sub", "")),
        avatar_url=info.get("picture"),
    )


# ─── GitLab ──────────────────────────────────────────────────────────────────

def get_gitlab_auth_url(redirect_uri: str) -> str:
    """Build GitLab OAuth2 authorization URL. Supports self-hosted via BASTION_GITLAB_BASE_URL."""
    settings = get_settings()
    state = _create_state(provider="gitlab")
    base = settings.gitlab_base_url.rstrip("/")
    return (
        f"{base}/oauth/authorize"
        f"?response_type=code"
        f"&client_id={settings.gitlab_client_id}"
        f"&redirect_uri={redirect_uri}"
        f"&scope=read_user"
        f"&state={state}"
    )


async def gitlab_callback(db: AsyncSession, code: str, redirect_uri: str,
                          state_data: dict | None = None) -> User:
    """Exchange GitLab auth code for tokens and find/create user. Returns User."""
    settings = get_settings()
    base = settings.gitlab_base_url.rstrip("/")
    async with aiohttp.ClientSession() as session:
        async with session.post(
            f"{base}/oauth/token",
            data={
                "client_id": settings.gitlab_client_id,
                "client_secret": settings.gitlab_client_secret,
                "code": code,
                "redirect_uri": redirect_uri,
                "grant_type": "authorization_code",
            },
        ) as resp:
            if resp.status != 200:
                raise AuthError("Failed to exchange GitLab auth code")
            token_data = await resp.json()

        async with session.get(
            f"{base}/api/v4/user",
            headers={"Authorization": f"Bearer {token_data['access_token']}"},
        ) as resp:
            if resp.status != 200:
                raise AuthError("Failed to get GitLab user info")
            info = await resp.json()

    email = info.get("email")
    if not email:
        raise AuthError("GitLab account has no email")

    # GitLab confirms email verification via the `confirmed_at` field on the
    # /user endpoint (only present for confirmed accounts). On self-hosted
    # GitLab with confirmation disabled this may always be set.
    email_verified = bool(info.get("confirmed_at"))

    return await _find_or_create_oauth_user(
        db, email=email, email_verified=email_verified,
        display_name=info.get("name", info.get("username", "")),
        provider="gitlab", provider_id=str(info["id"]),
        avatar_url=info.get("avatar_url"),
    )


# ─── Bitbucket ───────────────────────────────────────────────────────────────

def get_bitbucket_auth_url(redirect_uri: str) -> str:
    settings = get_settings()
    state = _create_state(provider="bitbucket")
    return (
        f"https://bitbucket.org/site/oauth2/authorize"
        f"?response_type=code"
        f"&client_id={settings.bitbucket_client_id}"
        f"&redirect_uri={redirect_uri}"
        f"&state={state}"
    )


async def bitbucket_callback(db: AsyncSession, code: str, redirect_uri: str,
                             state_data: dict | None = None) -> User:
    settings = get_settings()
    async with aiohttp.ClientSession() as session:
        async with session.post(
            "https://bitbucket.org/site/oauth2/access_token",
            data={"grant_type": "authorization_code", "code": code, "redirect_uri": redirect_uri},
            auth=aiohttp.BasicAuth(settings.bitbucket_client_id, settings.bitbucket_client_secret),
        ) as resp:
            if resp.status != 200:
                raise AuthError("Failed to exchange Bitbucket auth code")
            token_data = await resp.json()

        bearer = {"Authorization": f"Bearer {token_data['access_token']}"}
        async with session.get("https://api.bitbucket.org/2.0/user/emails", headers=bearer) as resp:
            emails_data = await resp.json() if resp.status == 200 else {}

        # Pick the primary email. Bitbucket exposes `is_confirmed` per email;
        # only treat as verified when both primary AND confirmed.
        primary = next((e for e in emails_data.get("values", []) if e.get("is_primary")), None)
        email = primary["email"] if primary else None
        email_verified = bool(primary and primary.get("is_confirmed"))
        if not email:
            raise AuthError("Bitbucket account has no primary email")

        async with session.get("https://api.bitbucket.org/2.0/user", headers=bearer) as resp:
            if resp.status != 200:
                raise AuthError("Failed to get Bitbucket user info")
            info = await resp.json()

    return await _find_or_create_oauth_user(
        db, email=email, email_verified=email_verified,
        display_name=info.get("display_name", ""),
        provider="bitbucket", provider_id=info.get("uuid", ""),
        avatar_url=None,
    )


# ─── Twitch ──────────────────────────────────────────────────────────────────

def get_twitch_auth_url(redirect_uri: str) -> str:
    settings = get_settings()
    state = _create_state(provider="twitch")
    return (
        f"https://id.twitch.tv/oauth2/authorize"
        f"?response_type=code"
        f"&client_id={settings.twitch_client_id}"
        f"&redirect_uri={redirect_uri}"
        f"&scope=openid%20user%3Aread%3Aemail"
        f"&state={state}"
    )


async def twitch_callback(db: AsyncSession, code: str, redirect_uri: str,
                          state_data: dict | None = None) -> User:
    settings = get_settings()
    async with aiohttp.ClientSession() as session:
        async with session.post(
            "https://id.twitch.tv/oauth2/token",
            data={
                "client_id": settings.twitch_client_id,
                "client_secret": settings.twitch_client_secret,
                "grant_type": "authorization_code",
                "code": code,
                "redirect_uri": redirect_uri,
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        ) as resp:
            if resp.status != 200:
                raise AuthError("Failed to exchange Twitch auth code")
            token_data = await resp.json()

        async with session.get(
            "https://id.twitch.tv/oauth2/userinfo",
            headers={"Authorization": f"Bearer {token_data['access_token']}"},
        ) as resp:
            if resp.status != 200:
                raise AuthError("Failed to get Twitch user info")
            info = await resp.json()

    email = info.get("email")
    if not email:
        raise AuthError("Twitch account has no email")

    # Twitch does not expose an email_verified claim through its OIDC
    # userinfo. Treat as unverified.
    email_verified = False

    return await _find_or_create_oauth_user(
        db, email=email, email_verified=email_verified,
        display_name=info.get("preferred_username", ""),
        provider="twitch", provider_id=str(info.get("sub", "")),
        avatar_url=info.get("picture"),
    )


# ─── Spotify ─────────────────────────────────────────────────────────────────

def get_spotify_auth_url(redirect_uri: str) -> str:
    settings = get_settings()
    state = _create_state(provider="spotify")
    return (
        f"https://accounts.spotify.com/authorize"
        f"?response_type=code"
        f"&client_id={settings.spotify_client_id}"
        f"&redirect_uri={redirect_uri}"
        f"&scope=user-read-email%20user-read-private"
        f"&state={state}"
    )


async def spotify_callback(db: AsyncSession, code: str, redirect_uri: str,
                           state_data: dict | None = None) -> User:
    settings = get_settings()
    async with aiohttp.ClientSession() as session:
        async with session.post(
            "https://accounts.spotify.com/api/token",
            data={"grant_type": "authorization_code", "code": code, "redirect_uri": redirect_uri},
            auth=aiohttp.BasicAuth(settings.spotify_client_id, settings.spotify_client_secret),
        ) as resp:
            if resp.status != 200:
                raise AuthError("Failed to exchange Spotify auth code")
            token_data = await resp.json()

        async with session.get(
            "https://api.spotify.com/v1/me",
            headers={"Authorization": f"Bearer {token_data['access_token']}"},
        ) as resp:
            if resp.status != 200:
                raise AuthError("Failed to get Spotify user info")
            info = await resp.json()

    email = info.get("email")
    if not email:
        raise AuthError("Spotify account has no email")

    # Spotify does not expose email verification status via its API.
    email_verified = False

    return await _find_or_create_oauth_user(
        db, email=email, email_verified=email_verified,
        display_name=info.get("display_name", ""),
        provider="spotify", provider_id=str(info.get("id", "")),
        avatar_url=(info.get("images") or [{}])[0].get("url"),
    )


# ─── Amazon (Login with Amazon) ──────────────────────────────────────────────

def get_amazon_auth_url(redirect_uri: str) -> str:
    settings = get_settings()
    state = _create_state(provider="amazon")
    return (
        f"https://www.amazon.com/ap/oa"
        f"?response_type=code"
        f"&client_id={settings.amazon_client_id}"
        f"&redirect_uri={redirect_uri}"
        f"&scope=profile"
        f"&state={state}"
    )


async def amazon_callback(db: AsyncSession, code: str, redirect_uri: str,
                          state_data: dict | None = None) -> User:
    settings = get_settings()
    async with aiohttp.ClientSession() as session:
        async with session.post(
            "https://api.amazon.com/auth/o2/token",
            data={
                "grant_type": "authorization_code",
                "code": code,
                "redirect_uri": redirect_uri,
                "client_id": settings.amazon_client_id,
                "client_secret": settings.amazon_client_secret,
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        ) as resp:
            if resp.status != 200:
                raise AuthError("Failed to exchange Amazon auth code")
            token_data = await resp.json()

        async with session.get(
            "https://api.amazon.com/user/profile",
            headers={"Authorization": f"Bearer {token_data['access_token']}"},
        ) as resp:
            if resp.status != 200:
                raise AuthError("Failed to get Amazon user info")
            info = await resp.json()

    email = info.get("email")
    if not email:
        raise AuthError("Amazon account has no email")

    # Login with Amazon profile endpoint does not expose email verification.
    # Amazon's account email is generally verified at the account level, but
    # we have no per-call signal so we treat as unverified.
    email_verified = False

    return await _find_or_create_oauth_user(
        db, email=email, email_verified=email_verified,
        display_name=info.get("name", ""),
        provider="amazon", provider_id=str(info.get("user_id", "")),
        avatar_url=None,
    )


# ─── Salesforce ──────────────────────────────────────────────────────────────

def get_salesforce_auth_url(redirect_uri: str) -> str:
    settings = get_settings()
    state = _create_state(provider="salesforce")
    return (
        f"https://login.salesforce.com/services/oauth2/authorize"
        f"?response_type=code"
        f"&client_id={settings.salesforce_client_id}"
        f"&redirect_uri={redirect_uri}"
        f"&scope=openid%20email%20profile"
        f"&state={state}"
    )


async def salesforce_callback(db: AsyncSession, code: str, redirect_uri: str,
                              state_data: dict | None = None) -> User:
    settings = get_settings()
    async with aiohttp.ClientSession() as session:
        async with session.post(
            "https://login.salesforce.com/services/oauth2/token",
            data={
                "grant_type": "authorization_code",
                "code": code,
                "redirect_uri": redirect_uri,
                "client_id": settings.salesforce_client_id,
                "client_secret": settings.salesforce_client_secret,
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        ) as resp:
            if resp.status != 200:
                raise AuthError("Failed to exchange Salesforce auth code")
            token_data = await resp.json()

        instance_url = token_data.get("instance_url", "https://login.salesforce.com")
        async with session.get(
            f"{instance_url}/services/oauth2/userinfo",
            headers={"Authorization": f"Bearer {token_data['access_token']}"},
        ) as resp:
            if resp.status != 200:
                raise AuthError("Failed to get Salesforce user info")
            info = await resp.json()

    email = info.get("email")
    if not email:
        raise AuthError("Salesforce account has no email")

    # Salesforce userinfo includes `email_verified` per the OIDC spec.
    email_verified = bool(info.get("email_verified", False))

    return await _find_or_create_oauth_user(
        db, email=email, email_verified=email_verified,
        display_name=info.get("name", ""),
        provider="salesforce", provider_id=str(info.get("user_id", "")),
        avatar_url=info.get("photos", {}).get("thumbnail"),
    )


# ─── Yahoo ───────────────────────────────────────────────────────────────────

def get_yahoo_auth_url(redirect_uri: str) -> str:
    settings = get_settings()
    state = _create_state(provider="yahoo")
    return (
        f"https://api.login.yahoo.com/oauth2/request_auth"
        f"?response_type=code"
        f"&client_id={settings.yahoo_client_id}"
        f"&redirect_uri={redirect_uri}"
        f"&scope=openid%20email%20profile"
        f"&state={state}"
    )


async def yahoo_callback(db: AsyncSession, code: str, redirect_uri: str,
                         state_data: dict | None = None) -> User:
    settings = get_settings()
    async with aiohttp.ClientSession() as session:
        async with session.post(
            "https://api.login.yahoo.com/oauth2/get_token",
            data={"grant_type": "authorization_code", "code": code, "redirect_uri": redirect_uri},
            auth=aiohttp.BasicAuth(settings.yahoo_client_id, settings.yahoo_client_secret),
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        ) as resp:
            if resp.status != 200:
                raise AuthError("Failed to exchange Yahoo auth code")
            token_data = await resp.json()

        async with session.get(
            "https://api.login.yahoo.com/openid/v1/userinfo",
            headers={"Authorization": f"Bearer {token_data['access_token']}"},
        ) as resp:
            if resp.status != 200:
                raise AuthError("Failed to get Yahoo user info")
            info = await resp.json()

    email = info.get("email")
    if not email:
        raise AuthError("Yahoo account has no email")

    # Yahoo's OIDC userinfo exposes `email_verified`.
    email_verified = bool(info.get("email_verified", False))

    return await _find_or_create_oauth_user(
        db, email=email, email_verified=email_verified,
        display_name=info.get("name", ""),
        provider="yahoo", provider_id=str(info.get("sub", "")),
        avatar_url=info.get("picture"),
    )


# ─── Auth0 (upstream IdP) ────────────────────────────────────────────────────

def get_auth0_auth_url(redirect_uri: str) -> str:
    settings = get_settings()
    state = _create_state(provider="auth0")
    domain = settings.auth0_domain
    return (
        f"https://{domain}/authorize"
        f"?response_type=code"
        f"&client_id={settings.auth0_client_id}"
        f"&redirect_uri={redirect_uri}"
        f"&scope=openid%20email%20profile"
        f"&state={state}"
    )


async def auth0_callback(db: AsyncSession, code: str, redirect_uri: str,
                         state_data: dict | None = None) -> User:
    settings = get_settings()
    domain = settings.auth0_domain
    async with aiohttp.ClientSession() as session:
        async with session.post(
            f"https://{domain}/oauth/token",
            json={
                "grant_type": "authorization_code",
                "client_id": settings.auth0_client_id,
                "client_secret": settings.auth0_client_secret,
                "code": code,
                "redirect_uri": redirect_uri,
            },
        ) as resp:
            if resp.status != 200:
                raise AuthError("Failed to exchange Auth0 auth code")
            token_data = await resp.json()

        async with session.get(
            f"https://{domain}/userinfo",
            headers={"Authorization": f"Bearer {token_data['access_token']}"},
        ) as resp:
            if resp.status != 200:
                raise AuthError("Failed to get Auth0 user info")
            info = await resp.json()

    email = info.get("email")
    if not email:
        raise AuthError("Auth0 account has no email")

    # Auth0 OIDC userinfo includes email_verified per spec.
    email_verified = bool(info.get("email_verified", False))

    return await _find_or_create_oauth_user(
        db, email=email, email_verified=email_verified,
        display_name=info.get("name", ""),
        provider="auth0", provider_id=str(info.get("sub", "")),
        avatar_url=info.get("picture"),
    )


# ─── Microsoft (Azure AD / personal) ────────────────────────────────────────

def get_microsoft_auth_url(redirect_uri: str) -> str:
    """Build Microsoft (Azure AD v2.0) OAuth2 authorization URL.

    Tenant is configurable via `microsoft_tenant`:
      - 'common' (default): both work + personal accounts
      - 'organizations': work accounts only
      - 'consumers': personal accounts only
      - <tenant-guid> or domain: single-tenant
    """
    settings = get_settings()
    state = _create_state(provider="microsoft")
    tenant = settings.microsoft_tenant or "common"
    return (
        f"https://login.microsoftonline.com/{tenant}/oauth2/v2.0/authorize"
        f"?response_type=code"
        f"&client_id={settings.microsoft_client_id}"
        f"&redirect_uri={redirect_uri}"
        f"&scope=openid%20email%20profile%20User.Read%20offline_access"
        f"&state={state}"
        f"&response_mode=query"
    )


async def microsoft_callback(db: AsyncSession, code: str, redirect_uri: str,
                             state_data: dict | None = None) -> User:
    """Exchange Microsoft auth code for tokens, fetch profile via Graph, find/create user."""
    settings = get_settings()
    tenant = settings.microsoft_tenant or "common"
    async with aiohttp.ClientSession() as session:
        async with session.post(
            f"https://login.microsoftonline.com/{tenant}/oauth2/v2.0/token",
            data={
                "grant_type": "authorization_code",
                "client_id": settings.microsoft_client_id,
                "client_secret": settings.microsoft_client_secret,
                "code": code,
                "redirect_uri": redirect_uri,
                "scope": "openid email profile User.Read offline_access",
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        ) as resp:
            if resp.status != 200:
                raise AuthError("Failed to exchange Microsoft auth code")
            token_data = await resp.json()

        # Microsoft Graph /me returns profile incl. mail / userPrincipalName / displayName / id.
        async with session.get(
            "https://graph.microsoft.com/v1.0/me",
            headers={"Authorization": f"Bearer {token_data['access_token']}"},
        ) as resp:
            if resp.status != 200:
                raise AuthError("Failed to get Microsoft Graph user info")
            info = await resp.json()

    email = info.get("mail") or info.get("userPrincipalName")
    if not email:
        raise AuthError("Microsoft account has no email or UPN")

    # email_verified comes from the id_token claim. Microsoft does NOT include it
    # in Graph /me. If absent, treat as unverified — caller can prompt OTP.
    id_claims = _decode_id_token_claims(token_data.get("id_token"))
    email_verified = bool(id_claims.get("email_verified", False))

    return await _find_or_create_oauth_user(
        db,
        email=email,
        email_verified=email_verified,
        display_name=info.get("displayName") or email.split("@")[0],
        provider="microsoft",
        provider_id=str(info.get("id", "")),
        avatar_url=None,  # Graph photo requires a separate /me/photo/$value call
        extra_profile={
            "given_name": info.get("givenName"),
            "surname": info.get("surname"),
            "job_title": info.get("jobTitle"),
            "office_location": info.get("officeLocation"),
            "preferred_language": info.get("preferredLanguage"),
            "user_principal_name": info.get("userPrincipalName"),
            "tenant": settings.microsoft_tenant,
        },
    )


# ─── Facebook ────────────────────────────────────────────────────────────────

def get_facebook_auth_url(redirect_uri: str) -> str:
    """Build Facebook OAuth2 authorization URL."""
    settings = get_settings()
    state = _create_state(provider="facebook")
    return (
        "https://www.facebook.com/v18.0/dialog/oauth"
        f"?client_id={settings.facebook_client_id}"
        f"&redirect_uri={redirect_uri}"
        f"&scope=email,public_profile"
        f"&state={state}"
        f"&response_type=code"
    )


async def facebook_callback(db: AsyncSession, code: str, redirect_uri: str,
                            state_data: dict | None = None) -> User:
    """Exchange Facebook auth code for tokens and find/create user."""
    settings = get_settings()
    async with aiohttp.ClientSession() as session:
        async with session.get(
            "https://graph.facebook.com/v18.0/oauth/access_token",
            params={
                "client_id": settings.facebook_client_id,
                "client_secret": settings.facebook_client_secret,
                "redirect_uri": redirect_uri,
                "code": code,
            },
        ) as resp:
            if resp.status != 200:
                raise AuthError("Failed to exchange Facebook auth code")
            token_data = await resp.json()

        async with session.get(
            "https://graph.facebook.com/v18.0/me",
            params={
                "fields": "id,email,name,picture",
                "access_token": token_data["access_token"],
            },
        ) as resp:
            if resp.status != 200:
                raise AuthError("Failed to get Facebook user info")
            info = await resp.json()

    email = info.get("email")
    if not email:
        # Facebook users can refuse the email permission. Fall back to the FB UID
        # as a synthetic local part — not ideal, caller may want OTP follow-up.
        raise AuthError("Facebook account did not share email; ask user to retry with email scope")

    # Facebook Graph does not return verified status. Treat as unverified.
    email_verified = False

    avatar = None
    if isinstance(info.get("picture"), dict):
        data = info["picture"].get("data") or {}
        avatar = data.get("url")

    return await _find_or_create_oauth_user(
        db,
        email=email,
        email_verified=email_verified,
        display_name=info.get("name") or email.split("@")[0],
        provider="facebook",
        provider_id=str(info.get("id", "")),
        avatar_url=avatar,
        extra_profile={
            "first_name": info.get("first_name"),
            "last_name": info.get("last_name"),
            "short_name": info.get("short_name"),
        },
    )


# ─── Apple Sign-in ───────────────────────────────────────────────────────────

def _build_apple_client_secret() -> str:
    """Build the Apple client_secret JWT signed with ECDSA P-256 per Apple spec.

    https://developer.apple.com/documentation/sign_in_with_apple/generate_and_validate_tokens
    Header: alg=ES256, kid=<apple_key_id>
    Claims: iss=<apple_team_id>, sub=<apple_client_id>, aud=https://appleid.apple.com,
            iat=<now>, exp=<now + 6 months>
    Private key: ECDSA P-256 PEM (downloaded from Apple Developer portal).
    """
    from utils import jwt_codec as jose_jwt
    settings = get_settings()
    if not (settings.apple_team_id and settings.apple_client_id and settings.apple_key_id and settings.apple_private_key):
        raise AuthError("Apple OAuth not configured (apple_team_id/client_id/key_id/private_key required)")
    now = int(time.time())
    headers = {"kid": settings.apple_key_id, "alg": "ES256"}
    claims = {
        "iss": settings.apple_team_id,
        "sub": settings.apple_client_id,
        "aud": "https://appleid.apple.com",
        "iat": now,
        "exp": now + 60 * 60 * 24 * 180,  # 6 months
    }
    return jose_jwt.encode(claims, settings.apple_private_key, algorithm="ES256", headers=headers)


async def _verified_apple_id_claims(id_token: str | None, state_data: dict | None) -> dict:
    # covers: BAS-001
    """Validate identity before using any Apple claim for account linking.

    Apple requires signature, issuer, audience, expiry and authentication nonce:
    https://developer.apple.com/documentation/signinwithapple/verifying-a-user
    Only the fixed provider JWKS is consulted; token jku/x5u URLs are ignored.
    """
    from utils import jwt_codec as jwt
    client_id = get_settings().apple_client_id
    expected_nonce = (state_data or {}).get("nonce")
    if not isinstance(id_token, str) or not id_token or not client_id:
        raise AuthError("Apple identity token validation failed")
    if not isinstance(expected_nonce, str) or not expected_nonce:
        raise AuthError("Apple sign-in must start a new authentication flow")
    try:
        header = jwt.get_unverified_header(id_token)
        # Apple's public JWKS publishes RSA/RS256 identity signing keys.
        # ES256 is used for our separate client secret, never trusted here.
        if header.get("alg") != "RS256" or not isinstance(header.get("kid"), str) or not header["kid"]:
            raise AuthError("Apple identity token validation failed")
        signing_key = await asyncio.to_thread(_APPLE_JWKS.get_signing_key_from_jwt, id_token)
        claims = jwt.decode(
            id_token, signing_key.key, algorithms=["RS256"],
            audience=client_id, issuer="https://appleid.apple.com",
            options={"require": ["iss", "aud", "exp", "iat", "sub", "nonce"],
                     "verify_iat": True, "strict_aud": True},
        )
        nonce = claims["nonce"]
        if not isinstance(nonce, str) or not hmac.compare_digest(nonce.encode("utf-8"), expected_nonce.encode("utf-8")):
            raise AuthError("Apple identity token validation failed")
        if not isinstance(claims["sub"], str) or not claims["sub"]:
            raise AuthError("Apple identity token validation failed")
        return claims
    except (PyJWTError, ValueError, TypeError):
        # Never expose token contents, signing material or provider error detail.
        raise AuthError("Apple identity token validation failed") from None


def get_apple_auth_url(redirect_uri: str) -> str:
    """Build Apple Sign-in OAuth2 authorization URL.

    Apple requires response_mode=form_post (not query). The callback handler must
    read POST body params, not query string. Apple will only return name + email
    on FIRST consent — subsequent logins return only `sub`.
    """
    settings = get_settings()
    nonce = secrets.token_urlsafe(32)  # covers: BAS-001
    state = _create_state(provider="apple", nonce=nonce)
    return (
        "https://appleid.apple.com/auth/authorize"
        f"?response_type=code"
        f"&response_mode=form_post"
        f"&client_id={settings.apple_client_id}"
        f"&redirect_uri={redirect_uri}"
        f"&scope=name%20email"
        f"&state={state}"
        f"&nonce={nonce}"
    )


async def apple_callback(db: AsyncSession, code: str, redirect_uri: str,
                         state_data: dict | None = None,
                         user_payload: dict | None = None) -> User:
    """Exchange Apple auth code for tokens and find/create user.

    `user_payload` is Apple's first-login-only `user` field (POST body). It contains
    {"name":{"firstName","lastName"},"email":"..."} and is the ONLY way to learn
    the user's name. Subsequent logins return just `sub`/`email` from the id_token.
    """
    client_secret = _build_apple_client_secret()
    async with aiohttp.ClientSession() as session:
        async with session.post(
            "https://appleid.apple.com/auth/token",
            data={
                "grant_type": "authorization_code",
                "client_id": get_settings().apple_client_id,
                "client_secret": client_secret,
                "code": code,
                "redirect_uri": redirect_uri,
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        ) as resp:
            if resp.status != 200:
                raise AuthError("Failed to exchange Apple auth code")
            token_data = await resp.json()

    id_claims = await _verified_apple_id_claims(token_data.get("id_token"), state_data)
    sub = id_claims.get("sub")
    if not sub:
        raise AuthError("Apple id_token missing sub claim")

    email = id_claims.get("email")  # Only the validated, signed identity can supply email.
    if not email:
        # Apple lets users hide their real email behind a relay; in that case the
        # id_token still has `email` (the relay address), so this branch is rare.
        raise AuthError("Apple Sign-in returned no email (user_payload + id_token both empty)")

    verified_claim = id_claims.get("email_verified", False)
    email_verified = verified_claim is True or verified_claim == "true"

    name_parts = (user_payload or {}).get("name") or {}
    if not isinstance(name_parts, dict):
        name_parts = {}
    display_name = " ".join(v for v in [name_parts.get("firstName"), name_parts.get("lastName")] if isinstance(v, str) and v).strip()
    if not display_name:
        display_name = email.split("@")[0]

    return await _find_or_create_oauth_user(
        db,
        email=email,
        email_verified=email_verified,
        display_name=display_name,
        provider="apple",
        provider_id=str(sub),
        avatar_url=None,
        # Note: is_private_relay is informational; downstream can warn if user
        # tries to enable email-required workflows.
    )
