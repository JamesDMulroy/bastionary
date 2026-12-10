# Device Registration, Attestation, Revocation, and Key Rotation for Bastion

## Overview

Bastion is a system for securely managing devices on a network. It allows for the registration, attestation, revocation, and key rotation of devices. This document outlines the process and procedures for these operations.

## Device Registration

A device registration is the process of adding a new device to the Bastion system. The following are the steps to register a device:

1.  **Create a new device identity**: The device creates a new identity using a cryptographic key pair (public and private key). The public key is used by the system to verify the device's identity.
2.  **Create a new device certificate**: The device creates a new certificate using its public key and a random identifier. The certificate is used to verify the device's identity.
3.  **Send attestation request**: The device sends an attestation request to the Bastion system with its certificate.
4.  **Verify attestation**: The Bastion system verifies the attestation request and creates a new device entry in the database.
5.  **Store device identity**: The Bastion system stores the device's identity and certificate for future reference.

## Attestation

Attestation is the process of verifying a device's identity with the Bastion system. The following are the steps to attest a device:

1.  **Create attestation request**: The device sends an attestation request to the Bastion system with its certificate.
2.  **Verify identity**: The Bastion system verifies the device's identity using its certificate.
3.  **Return attestation response**: The Bastion system returns a response to the device indicating whether its identity was verified successfully.

## Revocation

Revocation is the process of removing a device from the Bastion system. The following are the steps to revoke a device:

1.  **Create revocation request**: The administrator sends a revocation request to the Bastion system with the device's identity.
2.  **Remove device entry**: The Bastion system removes the device's entry from the database.
3.  **Return revocation response**: The Bastion system returns a response to the administrator indicating whether the device was revoked successfully.

## Key Rotation

Key rotation is the process of rotating a device's identity key pair. The following are the steps to rotate a device's key:

1.  **Create new key pair**: The device creates a new key pair (public and private key).
2.  **Create new certificate**: The device creates a new certificate using its new public key and a random identifier.
3.  **Send new attestation request**: The device sends a new attestation request to the Bastion system with its new certificate.
4.  **Verify new attestation**: The Bastion system verifies the new attestation request and updates the device's entry in the database.

## Security Considerations

*   All data exchange between the device and the Bastion system is encrypted using a secure protocol (e.g. TLS).
*   All data stored in the Bastion system is encrypted at rest and in transit.
*   All devices must have their identity keys securely generated and stored.
*   All devices must have their certificates securely generated and stored.
