# Webhook-Signing Schemes
=======================

## HMAC-SHA256 Signing Scheme

Our API uses the HmacSHA256 signing scheme to ensure the integrity and authenticity of incoming webhook requests.

### How it Works

1.  The client generates a nonce, a random value used only once, which is appended to the request.
2.  The client signs the request payload with their private key and the nonce, using the HmacSHA256 scheme.
3.  The resulting signature is sent to our server, which verifies the signature against the nonce and the public key.

### HmacSHA256 Signing Process

1.  Generate a random nonce (8-32 bytes in length)
2.  Append the nonce to the request payload
3.  Calculate the HmacSHA256 of the request payload and nonce using the client's private key
4.  Append the signature to the request

### Replay Protection

To protect against replay attacks, we use the `X-Hmacsha256-Signature` header, which includes the nonce and the signature. We also use a timestamp in the header, which is verified against the expected timestamp.

### Key Rotation

To protect against key rotation, we use a `X-Hmacsha256-Pubkey` header, which includes the client's public key. When the client's private key changes, the public key is updated accordingly.

### Verification Example

```json
GET /webhook/endpoint
X-Hmacsha256-Signature: <nonce> <signature>
X-Hmacsha256-Pubkey: <publickey>

### Expected Response

If the verification is successful, the server responds with a 200 OK status code. If the verification fails, the server responds with a 401 Unauthorized status code.

### Troubleshooting

*   Check the client's public key and nonce are correct
*   Check the signature is correct and matches the client's public key
*   Check the request payload is correct and unmodified

### API Documentation

*   Client-side library: [Client Library](https://www.example.com/clientlibrary)
*   Server-side library: [Server Library](https://www.example.com/serverlibrary)

Note: This is a Markdown-based API documentation, and it's not recommended to be used directly as a production-ready implementation guide. This is a simplified example to illustrate the basic concept of the HmacSHA256 signing scheme. You should refer to the actual API documentation for more detailed information and implementation details.
