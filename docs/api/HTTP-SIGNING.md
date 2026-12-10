# HTTP Message Signatures for Bastionary API

Bastionary uses a variant of RFC 9421 HTTP message signature for its API.
## Overview

Bastionary's API supports HTTP message signature, an extension to the original RFC 7230 HTTP message specification.
## Key Types

The API uses the following key types for signing:

*  `ed25519`
*  `ec` (NIST P-256)
*  `rsa2048`
*  `ec` (P-256)
*  `ec` (X25519)
*  `ec` (Ed25519)
*  `ec` (P-256)
*  `hmac`
## Signature Format

The signature format is as follows:
Signature: <header>
  : <key type>
  <key ID>
  <alg> <signaturespec>
  <headers>
  <message-body>
For example:
Signature: BastionaryAPI
  : ed25519
  1
  h'1'
  Bastionary-1-1
  GET /path?param=value
### Header

| Type | Purpose |
| --- | --- |
| Bastionary-Signature | The signature header for the Bastionary API |
| Bastionary-API-Key | The API key used for signing |

### Message-Body

The message-body is the actual content of the HTTP message, which can include any data that needs to be signed.
GET /path?param=value
### Key ID

The key ID is a unique identifier for the key used for signing.
1
### Key Type

The key type is one of the key types listed above.
ed25519
### Algorithm

The algorithm is the algorithm used for signing.
h'1'
### Signature Spec

The signature spec is a unique identifier for the signature, which is used to prevent replay attacks.
Bastionary-1-1
