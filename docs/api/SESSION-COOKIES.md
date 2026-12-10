`# Session Cookies

## Overview

The following is a list of attributes which can be applied to session cookies:

## HttpOnly

*   Used for security reasons as the cookie is only accessible by the web server, not JavaScript.
*   Can be used to store sensitive data such as user passwords or other security-related information.

## Secure

*   Ensures that the cookie is sent over a secure connection (HTTPS).
*   Should be used if the cookie contains sensitive data.

## SameSite=Lax

*   Restricts the cookie to only be sent with requests to a specific website.
*   Can be used to prevent CSRF attacks.

## Path

*   Specifies the path for which the cookie is valid.
*   Can be used to restrict the scope of the cookie.

## Example

```http
session_cookie_name=example-session-cookie
httpOnly=true
secure=true
samesite=Lax
path=/path/to/cookie

## Session Stores

*   There are two types of session stores:
*   `memory`: Session store is stored in memory.
*   `redis`: Session store is stored in Redis.
*   `file`: Session store is stored in a file.
