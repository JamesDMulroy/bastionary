# Attribution

Bastionary includes the following open-source components.

---

## Python Dependencies

All production dependencies are MIT, BSD, or Apache-2.0 licensed. One dependency (`ldap3`) carries an LGPLv3 license; see the note below.

| Package | Version | License | Notes |
|---------|---------|---------|-------|
| fastapi | 0.115.6 | MIT | Web framework |
| uvicorn | 0.34.0 | BSD-3-Clause | ASGI server |
| gunicorn | 23.0.0 | MIT | WSGI/ASGI process manager |
| sqlalchemy | 2.0.36 | MIT | ORM and database toolkit |
| aiosqlite | 0.20.0 | MIT | Async SQLite driver |
| asyncpg | 0.30.0 | Apache-2.0 | Async PostgreSQL driver |
| alembic | 1.14.1 | MIT | Database migrations |
| pydantic | 2.10.4 | MIT | Data validation |
| pydantic-settings | 2.7.1 | MIT | Settings management |
| python-jose | 3.5.0 | MIT | JSON Web Tokens (JWT) |
| passlib | 1.7.4 | BSD-2-Clause | Password hashing framework |
| bcrypt | 4.0.1 | Apache-2.0 | bcrypt password hashing |
| python-multipart | 0.0.18 | Apache-2.0 | Multipart form data parsing |
| httpx | 0.28.1 | BSD-3-Clause | Async HTTP client |
| slowapi | 0.1.9 | MIT | Rate limiting for FastAPI |
| packaging | 26.0 | Apache-2.0 / BSD-2-Clause | Version specifiers and utilities |
| pyotp | 2.9.0 | MIT | TOTP/HOTP (MFA) |
| qrcode | 8.2 | BSD | QR code image generation |
| cryptography | 46.0.3 | Apache-2.0 / BSD-3-Clause | Cryptographic primitives (RS256, ES256, Ed25519) |
| ldap3 | 2.9.1 | **LGPLv3** | LDAP/Active Directory integration — see note |
| python-json-logger | 4.1.0 | BSD-2-Clause | Structured JSON logging |
| sentry-sdk | 2.59.0 | MIT | Error and performance tracking |

### Note on ldap3 (LGPLv3)

`ldap3` is licensed under the GNU Lesser General Public License v3. Bastionary uses it as an unmodified, dynamically-linked library dependency. Using an unmodified LGPLv3 library from an MIT-licensed application is permitted; anyone who redistributes Bastionary can swap in their own build of `ldap3`. If `ldap3` is ever replaced or removed, this note should be deleted.

---

## JavaScript Dependencies (Bastionary Mail, `clients/mail`)

Direct production dependencies of each workspace. Transitive packages carry their own licences inside `node_modules`.

### Web (`apps/web`)

| Package | Version | License |
|---|---|---|
| `@lexical/react` | 0.44.0 | MIT |
| `@lexical/utils` | 0.44.0 | MIT |
| `@tanstack/react-virtual` | 3.15.5 | MIT |
| `jose` | 6.3.1 | MIT |
| `lexical` | 0.44.0 | MIT |
| `next` | 16.5.3 | MIT |
| `react` | 19.3.0 | MIT |
| `react-dom` | 19.2.4 | MIT |
| `redis` | 4.7.1 | MIT |

### Mobile (`apps/mobile`)

| Package | Version | License |
|---|---|---|
| `@expo-google-fonts/space-grotesk` | 0.4.1 | MIT AND OFL-1.1 |
| `expo` | 58.1.5 | MIT |
| `expo-auth-session` | 58.0.21 | MIT |
| `expo-font` | 58.0.12 | MIT |
| `expo-notifications` | 58.1.12 | MIT |
| `expo-router` | 58.1.2 | MIT |
| `expo-secure-store` | 58.0.4 | MIT |
| `expo-splash-screen` | 58.0.16 | MIT |
| `expo-status-bar` | 58.0.6 | MIT |
| `expo-system-ui` | 58.0.7 | MIT |
| `expo-web-browser` | 58.1.0 | MIT |
| `react` | 19.3.0 | MIT |
| `react-native` | 0.88.2 | MIT |
| `react-native-gesture-handler` | 3.3.0 | MIT |
| `react-native-reanimated` | 4.7.1 | MIT |
| `react-native-safe-area-context` | 5.11.1 | MIT |
| `react-native-screens` | 4.31.0 | MIT |

### Shared (`packages/core`)

| Package | Version | License |
|---|---|---|
| `isomorphic-dompurify` | 2.36.0 | MIT |
| `linkedom` | 0.18.15 | ISC |
| `mailparser` | 3.15.17 | MIT |

### SDK (`packages/sdk`)

No third-party runtime dependencies.

### Push relay (`infra/push-relay`)

No third-party runtime dependencies.

`@img/sharp-libvips-linux-x64` (LGPL-3.0-or-later) is the prebuilt libvips image library that Next.js loads through `sharp` at run time. It is shipped unmodified as a separate shared library and is not linked into Bastionary code; its source is at https://github.com/lovell/sharp-libvips.
Dual-licensed packages are used under their permissive option: `node-forge` (BSD-3-Clause).

No GPL or AGPL licence is present in the production dependency tree.

---

## Dataset / Model Acknowledgements

None. Bastionary does not bundle trained models or external datasets.

---

## License Texts

Full license texts for the dependencies above are available from their respective project repositories (links in parentheses):

- **MIT** — https://opensource.org/license/mit
- **Apache-2.0** — https://www.apache.org/licenses/LICENSE-2.0
- **BSD-2-Clause** — https://opensource.org/license/bsd-2-clause
- **BSD-3-Clause** — https://opensource.org/license/bsd-3-clause
- **LGPLv3** — https://www.gnu.org/licenses/lgpl-3.0.html
- **ISC** — https://opensource.org/license/isc-license-txt
- **OFL-1.1** — https://openfontlicense.org

---

*Generated 2026-05-13 from `pip-licenses` v5.5.5 against the installed environment.*
