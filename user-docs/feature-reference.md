# Bastionary — Feature Reference

## Authentication
- JWT access + refresh tokens
- Multi-factor authentication (TOTP, WebAuthn)
- API key management
- OAuth 2.0 / OIDC provider
- Social login (Google, GitHub)
- Session management
- Password policies (history, complexity, expiry)


## Teams & Organizations
- Team creation and management
- Role-based access control (RBAC)
- Permission system (200+ permissions)
- Organization hierarchy
- Team invitations
- Cross-org collaboration

## App Updates
- Update channels and staged rollouts
- Delta patches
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
- [Bastionary Mail](../docs/MAIL.md): mailboxes, JMAP, IMAP and SMTP.
- [Deployment](../docs/DEPLOYMENT.md): run it on your own server.
