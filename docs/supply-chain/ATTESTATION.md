**Attestation Artifact**

## SLSA (Secure Linux Supply-Chain Attestation)

### Artifact ID

* `docs/supply-chain/attestation/attestation-artifact`

### Artifact Description

This document describes the process and requirements for producing a attestation artifact in the SLSA (Secure Linux Supply-Chain Attestation) framework.

### Artifact Contents

The attestation artifact produced by this tool is a JSON file that contains information about the build process, build environment, and build output.

### Artifact Format

The artifact format is defined by the [SLSA Artifact Format](https://slsa.dev/spec/artifacts/).

### Distribution

The attestation artifact is distributed as a JSON file.

### Verifier

The verifier is responsible for checking the correctness of the attestation artifact. The verifier is a separate tool that takes the attestation artifact as input and produces a pass/fail output.

### Tool Requirements

The tool requirements for producing the attestation artifact are:

* The tool must be built with the latest version of the SLSA framework.
* The tool must be run in a secure environment.
* The tool must produce a JSON file that conforms to the SLSA artifact format.

### Tool Output

The tool output is a JSON file that contains the following information:

* Build metadata (e.g. build time, build date)
* Build environment information (e.g. operating system, compiler)
* Build output (e.g. build artifacts, build logs)

### Verification

The verification process is as follows:

1. The attestation artifact is produced by the tool.
2. The attestation artifact is distributed to the verifier.
3. The verifier checks the correctness of the attestation artifact using the SLSA verifier tool.
4. The verifier produces a pass/fail output.

### Notes

* The attestation artifact is a JSON file that contains information about the build process, build environment, and build output.
* The attestation artifact is produced by the tool using the SLSA framework.
* The attestation artifact is distributed to the verifier for verification.
