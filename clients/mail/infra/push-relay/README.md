# Bastionary Mail push relay

A small Node 20 daemon, with no dependencies, that forwards mailbox change
notifications to APNs (iOS) and FCM (Android) for the Bastionary Mail phone
app. Run it yourself next to your mail server. The phone app does not call it
yet, so you only need it once push notifications are wired up.

## Endpoints

| Method | Path | Purpose |
|---|---|---|
| GET | `/healthz` | Liveness |
| POST | `/register` | `{ token, platform: "ios" \| "android", accountId }` |
| POST | `/unregister` | `{ token }` |
| POST | `/notify` | `{ token \| accountId, payload }`: one device or one account, never everyone |

Every route except `/healthz` needs `Authorization: Bearer $PUSH_RELAY_SECRET`.
The relay will not start without a secret of at least 32 characters. Request
bodies are capped at 16 KB and the registry at 50,000 devices.

## Env

```
PORT=8787
HOST=127.0.0.1
PUSH_RELAY_SECRET=<at least 32 random characters>
APNS_ENV=production|sandbox
APNS_KEY_ID=...
APNS_TEAM_ID=...
APNS_BUNDLE_ID=<your app bundle id>
APNS_KEY_P8="<the contents of your AuthKey_XXXX.p8 file>"
FCM_PROJECT_ID=...
FCM_SERVICE_ACCOUNT_JSON='{"client_email":"...","private_key":"..."}'
```

## Run

```
npm test
npm start
```

Keep it on 127.0.0.1 and put your own reverse proxy with TLS in front of it.
