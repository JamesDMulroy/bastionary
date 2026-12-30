# Privacy

Bastionary is software you install and run yourself. Whoever runs a server is
responsible for the data on it and for telling their own users how it is handled.

## What the project collects

Nothing. The software sends no telemetry, usage statistics or crash reports to the
project or to anyone else. There are no accounts with the project, no sign-up and no
hosted service.

## What your server stores

Your server keeps what it needs to work, in the database and storage folder you
configure:

- accounts: email address, name, password hash, sign-in factors and sessions;
- audit records of sign-ins and administrative changes;
- mail, contacts, calendars and files that your users store in it.

Secrets such as signing keys and stored credentials are encrypted with
`BASTION_ENCRYPTION_KEY`.

## Outside services

The server only contacts another service when you configure one: an outgoing mail
relay, a sign-in provider (Google, Microsoft, SAML and others), object storage for
backups, a location lookup for sign-in checks (`BASTION_GEOIP_LOOKUP_URL`, off unless
set), or a payment provider if you turn on selling. Each receives only what that
feature needs.

When a password is checked against known breaches, only the first five characters of
its SHA-1 hash are sent to the Have I Been Pwned range service. The password itself never leaves your server.
