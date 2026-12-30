# Bastionary Mail server. Build from this folder:
#   docker build -t bastionary-mail servers/mail
# Configure with MAILSERVER_* variables (see deploy/mail.env.example) and keep
# the database on a volume.
#
# The server runs as the unprivileged "node" user, so inside the container SMTP
# listens on 2525; publish it as port 25 on the host: -p 25:2525.
FROM node:22-alpine

WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --omit=dev --no-audit --no-fund
COPY src ./src

ENV NODE_ENV=production \
    MAILSERVER_DB=/data/mail.db \
    MAILSERVER_PORT=8080 \
    MAILSERVER_SMTP_PORT=2525
RUN mkdir -p /data && chown node:node /data
VOLUME /data
EXPOSE 8080 2525 4190
USER node
HEALTHCHECK CMD wget -qO- http://127.0.0.1:8080/healthz || exit 1
CMD ["node", "src/main.mjs"]
