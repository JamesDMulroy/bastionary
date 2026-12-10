## Docs/Security/HEADERS.md

### Strict-Transport-Security
The `Strict-Transport-Security` (STS) header is used to configure the web browser's security policy for a specific site.

| Header Key | Value | Reasoning |
| --- | --- | --- |
| Strict-Transport-Security | max-age=<max_age> | Enables STS to ensure the connection is secure. |

### Content-Security-Policy
The `Content-Security-Policy` (CSP) header is used to define the content that is allowed to be executed by a web page.

| Header Key | Value | Reasoning |
| --- | --- | --- |
| Content-Security-Policy | default-src 'self'; | Enables strict policy for all content. |

### X-Frame-Options
The `X-Frame-Options` header is used to prevent clickjacking attacks.

| Header Key | Value | Reasoning |
| --- | --- | --- |
| X-Frame-Options | DENY | Disables clickjacking protection. |

### Referrer-Policy
The `Referrer-Policy` header is used to control the way the browser sends referers.

| Header Key | Value | Reasoning |
| --- | --- | --- |
| Referrer-Policy | no-referrer | Prevents browsers from sending referers. |

### Permissions-Policy
The `Permissions-Policy` header is used to define the permissions for a site, such as geolocation.

| Header Key | Value | Reasoning |
| --- | --- | --- |
| Permissions-Policy | default-src 'self'; | Enables strict policy for all permissions. |

### COOP/COEP
The `COOP/COEP` header is used to configure Content Security Policy and Opt-in/Out for Web Sockets.

| Header Key | Value | Reasoning |
| --- | --- | --- |
| COOP/COEP | default | Enables default configuration for COOP/COEP. |

Note: COOP/COEP is not supported by all browsers.

This information is for informational purposes only and is not a substitute for consulting official documentation.
