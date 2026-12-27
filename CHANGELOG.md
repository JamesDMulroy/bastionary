# Changelog

## Unreleased
- Optional licence sales through your own Stripe account (off by default; `docs/LICENCE-SALES.md`): guest checkout, a signed webhook that issues one licence per paid order, app activation tokens, a launch offer, in-app feedback, and download links after purchase (`CHECKOUT.CLAIM_ENTITLEMENT`, `DOWNLOAD.CLAIM_WITH_LICENSE`, `DOWNLOAD.GET_URL`).
- The default CORS origins include `http://tauri.localhost`, so Tauri desktop apps on Windows can call the API.
- First open-source release: self-hosted identity, SSO/SCIM, authorization, licensing, feature flags and audit.
- The browser client now lives in this repository (`sdk/js/`), with its generator (`scripts/generate_bastion_js.py`) and a test that fails when its command table falls behind the server.
- A fresh install sets itself up on first start: default roles, permissions and the first administrator (password from `BASTION_SUPERADMIN_PASSWORD`). No separate seed step, and it works in the Docker image. An administrator is never created with the placeholder password.
- `docker-compose.yml` no longer ships default secrets: `BASTION_JWT_SECRET` and `BASTION_SUPERADMIN_PASSWORD` must be set.
- `WEBHOOK.REGISTER` answers `VALIDATION_ERROR` with the reason for a refused URL or unknown event, instead of an internal error.
- Removed the hosted-service billing, payment, subscription, trial and affiliate code.
