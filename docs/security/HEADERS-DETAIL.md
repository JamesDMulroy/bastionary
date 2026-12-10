# Security Headers
The following headers are recommended for the `Bastionary` application:

### Content Security Policy (CSP)
Content-Security-Policy: default-src 'self'; 
This policy tells the browser to only allow content to be loaded from the current origin, helping to prevent cross-site scripting (XSS) attacks.

### HTTP Strict Transport Security (HSTS)
Strict-Transport-Security: ? (max-age=31536000)
This header tells the browser to only connect to the site over HTTPS, ensuring that all communication with the site is encrypted.

### Content Security Policy (COEP)
Content-Security-Policy: require-all
This policy tells the browser to require all content to be loaded from the same origin as the current page, preventing frame navigation attacks.

### X-Frame-Options (XFO)
X-Frame-Options: DENY
This header tells the browser not to render frames from the current origin, helping to prevent clickjacking attacks.

### Referrer-Policy (Referrer-Policy)
Referrer-Policy: no-referrer
This policy tells the browser not to send any referrer information to the site, preventing user tracking and fingerprinting attacks.

### Permissions Policy (Permissions Policy)
Permissions-Policy: require 'https', 'view', 'navigate', 'sharedWorker', 'worker', 'form', 'frame', 'image', 'object', 'embed', 'embed', 'applet', 'activex', 'unsandboxed', 'csp', 'form-navigate', 'frame-navigate', 'form-action', 'frame-action'
This policy outlines the permissions that the site is willing to grant to scripts, helping to prevent malicious scripts from accessing user data.
