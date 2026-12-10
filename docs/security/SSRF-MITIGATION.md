# SSRF-MITIGATION.md

## Secure-by-Default Architecture for Cloudflare Apps

### Overview

This document outlines the security measures that will be taken to address the Server-Side Request Forgery (SSRF) vulnerability in Cloudflare App development.

### Applicable Features

*   **outbound-call allowlist**: Only allowlisted domains will be able to make requests to the app.
*   **DNS pinning**: Verify that requests are coming from a trusted DNS server.
*   **metadata-IP filtering**: Only allow IP addresses that are explicitly trusted to interact with the app.

### Implementation

To implement these security measures:

1.  **outbound-call allowlist**: Add the following domains to the allowlist:

    *   `example.com`

2.  **DNS pinning**: Add the following DNS servers to the whitelist:

    *   `8.8.8.8`

    *   `1.1.1.1`

3.  **metadata-IP filtering**: Add the following IP addresses to the trusted IP addresses list:

    *   `192.0.2.1`

    *   `10.0.0.1`

### Verification

To verify that these security measures are in place, perform the following tests:

1.  **outbound-call allowlist**: Test that requests from unauthorized domains are blocked.

    *   Send a request from an unauthorized domain to the app.

    *   Verify that the request is blocked.

2.  **DNS pinning**: Test that requests are only accepted from the whitelisted DNS servers.

    *   Set up a testing environment to test DNS requests.

    *   Send a request to the app using the whitelisted DNS server.

    *   Verify that the request is accepted.

3.  **metadata-IP filtering**: Test that only authorized IP addresses can access the app.

    *   Set up a testing environment to test IP requests.

    *   Send a request from an unauthorized IP address to the app.

    *   Verify that the request is blocked.

### Troubleshooting

*   If you experience issues with the security measures not working as expected, please consult the Cloudflare documentation or seek assistance from Cloudflare support.

    *   Please note that these security measures are only as strong as the information provided to implement them.

    *   Make sure that all domains, DNS servers, and IP addresses are up-to-date and accurate.
