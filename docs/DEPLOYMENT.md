# Bastionary Deployment Guide

Production deployment on Ubuntu with PostgreSQL, nginx, systemd, and SSL.

## Prerequisites

- Ubuntu 22.04+ server
- Domain name pointing to server IP
- SSH access as root or sudo user

## 1. System Setup

```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y python3 python3-venv python3-pip nginx certbot python3-certbot-nginx postgresql postgresql-contrib ufw
```

## 2. PostgreSQL

```bash
sudo -u postgres psql <<EOF
CREATE USER bastionary WITH PASSWORD 'GENERATE-A-STRONG-PASSWORD';
CREATE DATABASE bastionary OWNER bastionary;
GRANT ALL PRIVILEGES ON DATABASE bastionary TO bastionary;
EOF
```

## 3. Deploy Code

From the repository root, package the root requirements file, application modules (migrations live in `app/alembic/`), seed scripts, and project metadata needed by the runtime:

```bash
tar -czf bastionary.tar.gz requirements.txt alembic.ini app/ scripts/ --exclude="__pycache__" --exclude="*.db" --exclude="venv" --exclude=".env"
scp bastionary.tar.gz user@server:/tmp/
```

On the server, unpack directly into the application working directory. `requirements.txt` is at that directory's root:

```bash
sudo useradd -r -m -s /bin/bash bastionary
sudo mkdir -p /opt/bastionary
sudo chown bastionary:bastionary /opt/bastionary
sudo -u bastionary tar -xzf /tmp/bastionary.tar.gz -C /opt/bastionary
sudo -u bastionary python3 -m venv /opt/bastionary/venv
sudo -u bastionary /opt/bastionary/venv/bin/pip install -r /opt/bastionary/requirements.txt
```

## 4. Environment Configuration

Create `/opt/bastionary/.env`; systemd explicitly loads it with `EnvironmentFile=` below. Settings use the `BASTION_` prefix.

```env
BASTION_DATABASE_URL=postgresql+asyncpg://bastionary:GENERATE-A-STRONG-PASSWORD@localhost:5432/bastionary
BASTION_JWT_SECRET=<at-least-32-random-characters>
BASTION_SUPERADMIN_EMAIL=admin@yourdomain.com
BASTION_SUPERADMIN_PASSWORD=<strong-password>
BASTION_DEBUG=false
BASTION_CORS_ORIGINS=["https://bastionary.yourdomain.com"]
BASTION_ENCRYPTION_KEY=<generated-fernet-key>
```

Generate secrets securely, then restrict file access:

```bash
sudo chmod 600 /opt/bastionary/.env
sudo chown bastionary:bastionary /opt/bastionary/.env
```

## 5. Database Initialization

Run the Alembic migrations from the repository root. The server sets up default roles, permissions and the first administrator by itself on its first start; the seed line does the same by hand and is safe to repeat (run it after an upgrade that adds permissions):

Run them through `systemd-run` so `.env` is read exactly as the service reads it. Sourcing the file in a shell (`set -a; . ./.env`) breaks values such as the JSON list in `BASTION_CORS_ORIGINS`.

```bash
RUN="sudo systemd-run --quiet --wait --pipe -p User=bastionary -p EnvironmentFile=/opt/bastionary/.env -p WorkingDirectory=/opt/bastionary"
$RUN /opt/bastionary/venv/bin/alembic upgrade head
$RUN /opt/bastionary/venv/bin/python scripts/seed.py
```

## 6. Systemd Service

Create `/etc/systemd/system/bastionary.service`:

```ini
[Unit]
Description=Bastionary API
After=network.target postgresql.service
Wants=postgresql.service

[Service]
Type=exec
User=bastionary
Group=bastionary
WorkingDirectory=/opt/bastionary
EnvironmentFile=/opt/bastionary/.env
Environment=PATH=/opt/bastionary/venv/bin:/usr/bin
ExecStart=/opt/bastionary/venv/bin/uvicorn main:app --app-dir /opt/bastionary/app --host 127.0.0.1 --port 8400 --workers 4
Restart=always
RestartSec=5
StandardOutput=journal
StandardError=journal
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=yes
ReadWritePaths=/opt/bastionary
PrivateTmp=yes

[Install]
WantedBy=multi-user.target
```

`main.py` lives in `app/`; `--app-dir` points uvicorn there. Enable it:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now bastionary
sudo systemctl status bastionary
```

## 7. Nginx and SSL

Configure nginx to proxy the domain to `http://127.0.0.1:8400`, preserving the `Host`, `X-Real-IP`, `X-Forwarded-For`, and `X-Forwarded-Proto` headers. Then enable the site and issue a certificate:

```bash
sudo ln -s /etc/nginx/sites-available/bastionary /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
sudo certbot --nginx -d bastionary.yourdomain.com
```

## 8. Verify

```bash
curl -i https://bastionary.yourdomain.com/health
```

The health route returns `{"status":"ok"}` when healthy.

## Updating

Create and upload a refreshed archive using the command in section 3, unpack it at `/opt/bastionary`, install root `requirements.txt`, run the migration command from section 5, then restart with `sudo systemctl restart bastionary`.

## Logs and Backups

```bash
sudo journalctl -u bastionary -n 100
sudo -u postgres pg_dump bastionary > /backups/bastionary.sql
```
