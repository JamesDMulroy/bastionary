# Two stages: build the Python environment, then copy it into a slim runtime
# image that has no compiler and runs as an unprivileged user.

FROM python:3.15-slim AS build
RUN apt-get update \
    && apt-get install -y --no-install-recommends gcc libpq-dev \
    && rm -rf /var/lib/apt/lists/*
COPY app/requirements.txt /tmp/requirements.txt
RUN python -m venv /opt/venv \
    && /opt/venv/bin/pip install --no-cache-dir -r /tmp/requirements.txt

FROM python:3.15-slim
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PATH=/opt/venv/bin:$PATH \
    BASTION_BACKUP_DIR=/app/data/backups \
    BASTION_EXPORT_DIR=/app/data/exports
RUN useradd --system --uid 10001 --home-dir /app --shell /usr/sbin/nologin bastionary
COPY --from=build /opt/venv /opt/venv
WORKDIR /app
# Code stays owned by root and read-only to the service; only /app/data and the
# /app directory entry itself (for a local SQLite file) are writable.
COPY app/ .
RUN mkdir -p /app/data/backups /app/data/exports /app/data/keep \
    && chown bastionary:bastionary /app /app/data /app/data/backups /app/data/exports /app/data/keep
USER bastionary

EXPOSE 8400
VOLUME ["/app/data"]

HEALTHCHECK --interval=30s --timeout=10s --start-period=10s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://localhost:8400/health', timeout=5)"]

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8400", "--workers", "4"]
