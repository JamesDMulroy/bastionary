# Attribution

Bastionary includes the following open-source components.

---

## Python Dependencies

All production dependencies are MIT, BSD, or Apache-2.0 licensed. One dependency (`ldap3`) carries an LGPLv3 license; see the note below for why this is compatible with SaaS distribution.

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

`ldap3` is licensed under the GNU Lesser General Public License v3. Bastionary uses it as an unmodified, dynamically-linked library dependency. Under the LGPL linking exception, using an LGPLv3 library in a larger application without modifying the library itself is permitted for proprietary and SaaS applications. No source-code disclosure obligations apply to Bastionary code. If `ldap3` is ever replaced or removed, this note should be deleted.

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

---

*Generated 2026-05-13 from `pip-licenses` v5.5.5 against the installed environment.*
