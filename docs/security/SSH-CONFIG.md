# SSH-CONFIG.md
## Overview

This document outlines the recommended SSH key types and hardening guidelines for Bastionary.

### SSH Key Types

*   **Default Key Type:** ECDSA (Elliptic Curve Digital Signature Algorithm) keys are recommended for new keys, as they offer better security and performance.
*   **Key Length:** Minimum key length of 2048 bits is required.
*   **Key Algorithm:** Only Ed25519 and ECDSA keys are supported.

### Hardening

*   **Key Generation:** Keys should be generated using `ssh-keygen` with the `--secure` option.
*   **Key Exchange Algorithm:** Only `ecdsa-sha2-nistp256` and `ed25519` are supported.

### ProxyJump

*   **ProxyJump:** Enabled by default for new connections.
*   **ProxyJump Host:** Specify the proxy host using the `ProxyJumpHost` directive in the SSH config file.

### Audit

*   **Key Generation Audit:** Regularly audit key generation to ensure they meet the minimum requirements.
*   **Key Exchange Algorithm Audit:** Regularly audit key exchange algorithms to ensure they meet the minimum requirements.

### Example SSH Config File

```bash
Host bastion
    ProxyJumpHost bastion.example.com
    IdentityFile /path/to/identity
    User bastion
    LogLevel DEBUG
    StrictHostKeyChecking ask
    UserKnownHostsFile /etc/ssh/known_hosts
    IdentitiesOnly yes
    LogLevel FINE
    PermitLocalHost "localhost"
    IdentitiesOnly yes
    User bastion

Host bastion2
    Hostname bastion2.example.com
    IdentityFile /path/to/identity
    User bastion
    LogLevel DEBUG
    StrictHostKeyChecking ask
    UserKnownHostsFile /etc/ssh/known_hosts
    IdentitiesOnly yes
    LogLevel FINE
    PermitLocalHost "localhost"
    IdentitiesOnly yes
    User bastion

Please replace `/path/to/identity` and `bastion2.example.com` with your actual paths and hostnames.
