# OAUTH-FLOWS

### Table of Contents

## Authorization Code Flow

### Overview

*   **Flow Type:** Authorization Code Flow with PKCE (Proof Key for Code Exchange)
*   **Grant Type:** `authorization_code`

### Endpoints

#### `GET /api/OAUTH-FLOWS/authorization-code`

*   **Summary:** Obtain an authorization code for a client.
*   **Request:** `GET /api/OAUTH-FLOWS/authorization-code?client_id=string&scope=string&redirect=string&state=string&code_challenge=string&code_challenge_method=string`
*   **Response:** `HTTP 200` with `code`

#### `GET /api/OAUTH-FLOWS/authorization-code/callback`

*   **Summary:** Exchange an authorization code for an access token.
*   **Request:** `GET /api/OAUTH-FLOWS/authorization-code/callback?code=string&client_id=string&redirect=string&code_challenge=string&code_challenge_method=string`
*   **Response:** `HTTP 200` with `access_token`

### Client Credentials Flow

### Overview

*   **Flow Type:** Client Credentials Flow
*   **Grant Type:** `client_credentials`

### Endpoints

#### `POST /api/OAUTH-FLOWS/client-credentials`

*   **Summary:** Obtain an access token using client credentials.
*   **Request:** `POST /api/OAUTH-FLOWS/client-credentials` with `client_id`, `scope`, `client_secret` and `client_secret`
*   **Response:** `HTTP 200` with `access_token`

### Device Code Flow

### Overview

*   **Flow Type:** Device Code Flow
*   **Grant Type:** `device_code`

### Endpoints

#### `POST /api/OAUTH-FLOWS/device-code`

*   **Summary:** Obtain an authorization code for a client.
*   **Request:** `POST /api/OAUTH-FLOWS/device-code` with `client_id` and `scope`
*   **Response:** `HTTP 200` with `device_code` and `user_code`

#### `POST /api/OAUTH-FLOWS/device-code/token`

*   **Summary:** Exchange a device code for an access token.
*   **Request:** `POST /api/OAUTH-FLOWS/device-code/token` with `device_code` and `user_code`
*   **Response:** `HTTP 200` with `access_token`

### Refresh Token Flow

### Overview

*   **Flow Type:** Refresh Token Flow
*   **Grant Type:** `refresh_token`

### Endpoints

#### `POST /api/OAUTH-FLOWS/refresh`

*   **Summary:** Refresh an access token.
*   **Request:** `POST /api/OAUTH-FLOWS/refresh` with `refresh_token`
*   **Response:** `HTTP 200` with `access_token`

### Rotation Token Flow

### Overview

*   **Flow Type:** Rotation Token Flow
*   **Grant Type:** `rotation_token`

### Endpoints

#### `POST /api/OAUTH-FLOWS/rotation`

*   **Summary:** Rotate a refresh token.
*   **Request:** `POST /api/OAUTH-FLOWS/rotation` with `refresh_token` and `client_id`
*   **Response:** `HTTP 200` with `refresh_token`
