# Quick start

Bastionary is free, open-source software that you host yourself. Everything below runs on your own machine — no outside service or account is involved.

## Run it with Python

1. Install Python 3.12 or newer, create and activate a virtual environment.
2. From the repository root, install dependencies: `pip install -r app/requirements.txt`
3. Start the API from the `app` folder (that is how the Docker image runs it): `cd app`, then
   `BASTION_DEBUG=true BASTION_SUPERADMIN_PASSWORD='choose-a-password' uvicorn main:app --port 8400`
   (PowerShell: `$env:BASTION_DEBUG="true"; $env:BASTION_SUPERADMIN_PASSWORD="choose-a-password"; uvicorn main:app --port 8400`).
   Debug mode is for your own machine only, never for a server other people can reach, and the administrator password must be 12 or more characters and used nowhere else. Debug mode is needed for a first run: with it off, the server refuses to start while `BASTION_JWT_SECRET` and `BASTION_SUPERADMIN_PASSWORD` still have their insecure defaults.
4. Check health with `curl http://localhost:8400/health`. A healthy response is `{"status":"ok"}`.
5. The first start sets up an empty database by itself: tables, default roles and permissions, and the first administrator, `admin@bastionary.dev` (set `BASTION_SUPERADMIN_EMAIL` to change it) with the password from `BASTION_SUPERADMIN_PASSWORD`. If that password is unset, no administrator is created; set it and start again. Sign in at `http://localhost:8400/login`.
6. A SQLite database is created automatically at `app/bastion.db` (beside `app/config.py`). For a real deployment, set `BASTION_DATABASE_URL` to a PostgreSQL SQLAlchemy async URL, for example `postgresql+asyncpg://bastionary:password@db-host:5432/bastionary`.

## Your first API call

Every operation is one `POST /api/v1/execute` with a command name and its parameters:

```bash
curl -s http://localhost:8400/api/v1/execute -H 'Content-Type: application/json'   -d '{"command":"AUTH.REGISTER","params":{"email":"dana@example.com","username":"dana","password":"CorrectHorseBatteryStaple!42"}}'
curl -s http://localhost:8400/api/v1/execute -H 'Content-Type: application/json'   -d '{"command":"AUTH.LOGIN","params":{"email":"dana@example.com","password":"CorrectHorseBatteryStaple!42"}}'
```

The login answer carries `data.access_token`; send it as `Authorization: Bearer <token>` on commands that need a signed-in user, such as `USER.ME`. Every answer has the same shape: `{"ok": true, "command": "...", "data": {...}, "error": null}`, or `ok: false` with `error.code` and `error.message`.

## Production settings

Before going live, set:

- `BASTION_JWT_SECRET` — at least 32 characters (e.g. `openssl rand -hex 32`)
- `BASTION_SUPERADMIN_PASSWORD`
- `BASTION_ENCRYPTION_KEY` — a Fernet key; the server refuses to start without it outside debug mode

All settings use the `BASTION_` prefix and can come from environment variables or a `.env` file read from the process working directory. See [DEPLOYMENT.md](DEPLOYMENT.md).

## Docker

`docker compose up --build` builds the API image (`Dockerfile`, which runs `uvicorn main:app` on port 8400) and starts it with PostgreSQL. Set `BASTION_JWT_SECRET` (32+ characters, e.g. `openssl rand -hex 32`) and `BASTION_SUPERADMIN_PASSWORD` in a `.env` file beside `docker-compose.yml` first; compose refuses to start without them. The first start creates the administrator, as above.
