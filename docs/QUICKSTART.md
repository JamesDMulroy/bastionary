# Quick start

Bastionary is free, open-source software that you host yourself. Everything below runs on your own machine — no outside service or account is involved.

## Run it with Python

1. Install Python 3.12, create and activate a virtual environment.
2. From the repository root, install dependencies: `pip install -r app/requirements.txt`
3. Start the API from the `app` folder (that is how the Docker image runs it): `cd app`, then `BASTION_DEBUG=true uvicorn main:app --port 8000` (PowerShell: `$env:BASTION_DEBUG="true"; uvicorn main:app --port 8000`).
   Debug mode is needed for a first run: with it off, the server refuses to start while `BASTION_JWT_SECRET` and `BASTION_SUPERADMIN_PASSWORD` still have their insecure defaults.
4. Check health with `curl http://localhost:8000/health`. A healthy response is `{"status":"ok"}`.
5. A SQLite database is created automatically at `app/bastion.db` (beside `app/config.py`). For a real deployment, set `BASTION_DATABASE_URL` to a PostgreSQL SQLAlchemy async URL, for example `postgresql+asyncpg://bastionary:password@db-host:5432/bastionary`.

## Production settings

Before going live, set:

- `BASTION_JWT_SECRET` — at least 32 characters (e.g. `openssl rand -hex 32`)
- `BASTION_SUPERADMIN_PASSWORD`
- `BASTION_ENCRYPTION_KEY` — without it, sensitive fields are stored without field-level encryption

All settings use the `BASTION_` prefix and can come from environment variables or a `.env` file read from the process working directory. See [DEPLOYMENT.md](DEPLOYMENT.md).

## Docker

`docker compose up --build` builds the API image (`Dockerfile`, which runs `uvicorn main:app` on port 8000) and starts PostgreSQL, Redis and nginx containers.

<!-- CHECK --> docker-compose.yml passes its env vars without the `BASTION_` prefix (`DATABASE_URL`, `JWT_SECRET`, `CORS_ORIGINS`, …), which `app/config.py` does not read (it only accepts `BASTION_*` names), and its nginx service mounts `./nginx.conf` and `./certs`, which do not exist in the repository. Plain `docker compose up --build` is not expected to work until those are fixed; see docker-compose.yml.
