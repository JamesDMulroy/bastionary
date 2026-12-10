**Security Considerations**
=====================

### JWT Rotation and Key Management

To ensure the integrity and confidentiality of the application, Bastionary implements a JWT rotation mechanism. This document outlines the key aspects of the JWT rotation process, including key generation, signing, and publishing.

### JWT Signing Keys

Bastionary uses a pair of signing keys to ensure the authenticity and integrity of the JWTs. The keys are generated using the following algorithm:

*   Key Generation: The private key is generated on the server side using a secure random number generator, while the public key is derived from the private key.
*   Key Size: The keys are 2048-bit RSA keys.
*   Key Rotation: The keys are rotated every 30 days.

### Key Publishing

The public key is published in a secure manner to prevent unauthorized access. The key publishing process involves the following steps:

*   **Kid Header**: A header is generated to uniquely identify the key set. The header includes the following information:
    *   Key ID: A unique identifier for the key set.
    *   Key Algorithm: The algorithm used to generate the key (e.g., RSA).
    *   Key Size: The size of the key (e.g., 2048).
*   **Key Set**: The public key is published along with the key ID and algorithm.

### Dual-Key Window

Bastionary implements a dual-key window to ensure that the application can handle key rotations seamlessly. The dual-key window allows for the following:

*   **Active Key**: The currently active key is used for signing and verification.
*   **Inactive Key**: The inactive key is used for backup and rotation purposes.
*   **Key Rotation**: When the rotation time is reached, the active key is rotated, and the inactive key becomes the new active key. The inactive key is then discarded.
