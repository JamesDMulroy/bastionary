# BINARY ATTESTATION

## COSIGN Attestation

This document outlines the process and requirements for binary attestation in COSIGN.

### Provenance Types

| Type        | Description                    | Location          |
|-------------|---------------------------|-------------------|
| **HAR**    | Hardware Attestation Report | `har` directory  |
| **SRI**    | Signed Root of Trust Report  | `sri` directory  |
| **SBOM**   | Software Bill of Materials   | `sbom` directory  |

### Verification Policy

To verify the attestation, the following files are required in the `cosign-attest` directory:

* `attestation.json`: A JSON file containing the attestation information.
* `har.json`: A JSON file containing the Hardware Attestation Report.
* `sri.json`: A JSON file containing the Signed Root of Trust Report.
* `sbom.json`: A JSON file containing the Software Bill of Materials report.

The verification process is as follows:

1. Extract the required files from the `cosign-attest` directory.
2. Parse the `attestation.json` file to extract the attestation information.
3. Validate the `har.json` file against the expected structure and content.
4. Validate the `sri.json` file against the expected structure and content.
5. Validate the `sbom.json` file against the expected structure and content.
6. Verify the digital signature of the attestation against the expected public key.

Note: The verification process may vary depending on the specific use case and requirements.
