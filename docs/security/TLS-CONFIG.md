# TLS Configuration

## Minimum TLS Version

*   **TLS 1.3**: The minimum recommended TLS version for this application is TLS 1.3.

## Cipher Suites

*   **Supported Cipher Suites:**

    *   **Recommended:** TLS_ECDHE_ECDS_WITH X448, TLS_ECDHE_RSA_WITH_AES_256_GCM_SHA256

    *   **Required:** TLS_ECDHE_RSA_WITH_AES_256_GCM_SHA256

## HSTS

*   **HSTS (HTTP Strict Transport Security)**: This application enforces HSTS with a minimum of 2 years for all domains.

## OCSP Stapling

*   **OCSP Stapling:** This application requires OCSP stapling for all connections.

**Note:** These settings are subject to change based on security recommendations and updates. Regular reviews and updates are performed to ensure the highest security standards are met.
