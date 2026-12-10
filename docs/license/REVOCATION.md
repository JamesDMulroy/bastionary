**REVOCATION.md**

# Revocation

Revocation is the process of removing a certificate from a trusted status.

## Overview

Revocation can be performed in several ways, including:

*   CRL (Certificate Revocation List)
*   OCSP (Online Certificate Status Protocol)
*   Offline revocation

### CRL Distribution

*   CRL is a list of revoked certificates
*   CRL is distributed to clients
*   Clients check CRL before accepting a certificate

### OCSP-Style Fast-Fail

*   OCSP is a more secure alternative to CRL
*   OCSP is used for online revocation
*   OCSP is faster and more secure than CRL

### Fraud Handling

*   Fraud is detected using OCSP
*   Fraud is handled by revoking the certificate

### Customer Comms

*   Customers are notified of revocation
*   Customers are given a reason for revocation

### Code

*   `revocation.py` - Python script for revocation
*   `ocsp.py` - Python script for OCSP

### Example Use Cases

*   Revoking a certificate due to fraud
*   Revoking a certificate due to expiration
*   Revoking a certificate due to misissuse
