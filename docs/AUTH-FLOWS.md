Here is the requested artifact:

# AUTH-FLOWS

A flow diagram illustrating the authentication and authorization process for Bastionary.

## Login

```sequence
title: Login Flow
sequence
+++
start
note: User requests login
accept: Client -> Server: POST /login
note: Server verifies credentials
accept: Server -> Client: 200 OK
note: Client receives login response
accept: Client -> Server: GET /
note: Server verifies session
accept: Server -> Client: 200 OK
note: Session established
end

## Signup

```sequence
title: Signup Flow
sequence
+++
start
note: User requests signup
accept: Client -> Server: POST /signup
note: Server verifies email address
accept: Server -> Client: 200 OK
note: Client receives signup response
accept: Client -> Server: GET /
note: Server verifies session
accept: Server -> Client: 200 OK
note: Session established
end

## Password Reset

```sequence
title: Password Reset Flow
sequence
+++
start
note: User requests password reset
accept: Client -> Server: POST /password_reset
note: Server verifies email address
accept: Server -> Client: 200 OK
note: Client receives reset password response
accept: Client -> Server: GET /
note: Server verifies session
accept: Server -> Client: 200 OK
note: Session established
end

## MFA (Multi-Factor Authentication)

```sequence
title: MFA Flow
sequence
+++
start
note: User requests MFA setup
accept: Client -> Server: POST /mfa_setup
note: Server generates MFA token
accept: Server -> Client: 200 OK
note: Client receives MFA token
accept: Client -> Server: POST /mfa_challenge
note: Server verifies MFA token
accept: Server -> Client: 200 OK
note: Session established
end

## Session Lifetime

```sequence
title: Session Lifetime Flow
sequence
+++
start
note: User session is active
accept: Server -> Client: 200 OK (keep alive)
note: Client receives keep alive response
accept: Client -> Server: POST /session_lifetime
note: Server updates session lifetime
accept: Server -> Client: 200 OK
note: Session lifetime updated
end

## Token Refresh

```sequence
title: Token Refresh Flow
sequence
+++
start
note: User session is active
accept: Client -> Server: POST /token_refresh
note: Server generates new token
accept: Server -> Client: 200 OK
note: Client receives new token
accept: Client -> Server: GET /
note: Server verifies session
accept: Server -> Client: 200 OK
note: Session established
end

## Logout

```sequence
title: Logout Flow
sequence
+++
start
note: User requests logout
accept: Client -> Server: POST /logout
note: Server invalidates session
accept: Server -> Client: 200 OK
note: Client receives logout response
accept: Client -> Server: GET /
note: Server no longer verifies session
accept: Server -> Client: 200 OK (access denied)
note: Session closed
end

Please note that this is a high-level representation of the flows and may not cover all edge cases or implementation details.
