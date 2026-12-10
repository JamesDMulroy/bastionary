`# Validation
This document describes the validation process for the app Bastionary, which checks whether it's running online or offline.

## Online Validation

When Bastionary is running online, it checks the following:

* The validation payload is signed with a valid signature from the server.
* The server's current time is within the allowed tolerance of the client's clock skew.

## Offline Validation

When Bastionary is running offline, it checks the following:

* The validation payload is signed with a valid signature from the client.
* The client's clock skew is within the allowed tolerance.

## Signed License Payload

The license payload is signed with a public key from the server. The client uses this public key to verify the signature.

## Clock Skew Tolerance

The clock skew tolerance is a value that represents the maximum allowed difference between the client's clock and the server's clock. This value is used to prevent clock skew attacks.

## Grace Period

The grace period is a time window within which the client can validate the payload even if the clock skew is outside the allowed tolerance. This allows for some flexibility in case the client's clock is not perfectly synchronized with the server's clock.

### Signed License Payload Format

* `signature`: The signature of the payload, signed with the server's public key.
* `payload`: The payload data.
* `expires_at`: The timestamp when the signature expires.
* `grace_period`: The timestamp of the start of the grace period.
