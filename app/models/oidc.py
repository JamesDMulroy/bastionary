"""OIDC client registration, authorization code, and refresh token models."""

import secrets
import uuid
from datetime import datetime

from database import Base
from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship


class OIDCClientSecret(Base):
    """Rotated client secrets — a client may have multiple active secrets during
    the grace period following a rotation."""
    __tablename__ = "oidc_client_secrets"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    client_id: Mapped[str] = mapped_column(String(64), ForeignKey("oidc_clients.client_id"), index=True)
    secret_hash: Mapped[str] = mapped_column(String(255))
    hint: Mapped[str] = mapped_column(String(8))  # first 8 chars of raw secret for identification
    is_current: Mapped[bool] = mapped_column(Boolean, default=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)  # None = never expires (current)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    revoked: Mapped[bool] = mapped_column(Boolean, default=False)

    client: Mapped["OIDCClient"] = relationship("OIDCClient", foreign_keys=[client_id], primaryjoin="OIDCClientSecret.client_id == OIDCClient.client_id")


class OIDCClient(Base):
    """Registered OIDC client (relying party)."""
    __tablename__ = "oidc_clients"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    client_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, default=lambda: secrets.token_urlsafe(24))
    client_secret_hash: Mapped[str] = mapped_column(String(255))
    client_name: Mapped[str] = mapped_column(String(255))
    redirect_uris: Mapped[str] = mapped_column(Text, default="")  # newline-separated URIs
    scopes: Mapped[str] = mapped_column(String(512), default="openid email profile")
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    # Per-client ID token signing algorithm; None means use global BASTION_JWT_ALGORITHM
    id_token_signing_alg: Mapped[str | None] = mapped_column(String(16), nullable=True)
    # JSON map: {"custom_claim": "user_field"} — merged into every ID token for this client
    custom_claims: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    # Whether consent is required (false = skip consent screen for trusted clients)
    require_consent: Mapped[bool] = mapped_column(Boolean, default=True)
    # "none" marks a public client (a phone or browser app that cannot keep a
    # secret): it has no secret and must use S256 PKCE. Anything else is a
    # confidential client that authenticates with its secret.
    token_endpoint_auth_method: Mapped[str] = mapped_column(
        String(32), default="client_secret_post", server_default="client_secret_post"
    )
    created_by: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())


class OIDCAuthorizationCode(Base):
    """Short-lived authorization code issued during the authorize flow."""
    __tablename__ = "oidc_authorization_codes"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    code: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    client_id: Mapped[str] = mapped_column(String(64), index=True)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"))
    redirect_uri: Mapped[str] = mapped_column(String(1024))
    scope: Mapped[str] = mapped_column(String(512), default="openid")
    nonce: Mapped[str | None] = mapped_column(String(256), nullable=True)
    code_challenge: Mapped[str | None] = mapped_column(String(256), nullable=True)
    code_challenge_method: Mapped[str | None] = mapped_column(String(10), nullable=True)
    used: Mapped[bool] = mapped_column(Boolean, default=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    user: Mapped["User"] = relationship("User", foreign_keys=[user_id])


class OIDCRefreshToken(Base):
    """Refresh tokens with family-based rotation and reuse detection (RFC 6749 §10.4)."""
    __tablename__ = "oidc_refresh_tokens"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    token_hash: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    client_id: Mapped[str] = mapped_column(String(64), index=True)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), index=True)
    scope: Mapped[str] = mapped_column(String(512), default="openid")
    # All tokens in a rotation chain share the same family_id; reuse = revoke entire family
    family_id: Mapped[str] = mapped_column(String(36), index=True, default=lambda: str(uuid.uuid4()))
    revoked: Mapped[bool] = mapped_column(Boolean, default=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
