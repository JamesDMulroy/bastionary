# Bastionary — Feature Reference

## Authentication
- JWT access + refresh tokens
- Multi-factor authentication (TOTP, WebAuthn)
- API key management
- OAuth 2.0 / OIDC provider
- Social login (Google, GitHub)
- Session management
- Password policies (history, complexity, expiry)

## Licensing
- License key generation (SF-XXXX-XXXX-XXXX format)
- Online and offline validation
- Machine fingerprint binding
- Activation/deactivation
- Grace period support
- Tier-based feature gating


## Teams & Organizations
- Team creation and management
- Role-based access control (RBAC)
- Permission system (200+ permissions)
- Organization hierarchy
- Team invitations
- Cross-org collaboration

## Products & Downloads
- Product catalog management
- Version tracking
- Secure download URLs
- Changelog management
- Update checking API

## Admin
- User management (CRUD, bulk import/export)
- Audit log with full request tracing
- Database backup/restore
- Feature flags (boolean, percentage, tier-based)
- Rate limiting (per-user, per-tier, per-endpoint)
- Access control (IP bans, geo-blocking)

## Security
- bcrypt password hashing
- CORS configuration
- Rate limiting middleware
- Bot detection
- IP-based access control
- Audit trail
- GDPR data export/deletion

## Guides
- [Licensing](licensing.md): register an app, issue licences, trials, entitlements and offline licences.
- [Selling and updates](selling-and-updates.md): roles, publishing updates, and selling through your own payment provider.
- [Payment providers](../docs/PAYMENTS.md): provider settings, webhooks and payment commands.
