Here is the code:
# REPRODUCIBLE-BUILDS.md

## Introduction

This section describes the process and requirements for reproducible builds, which are builds that can be
recreated exactly by anyone with the same input files and environment, and the same version of
Bastionary.

## Deterministic Build

A deterministic build is a build that can be recreated exactly by anyone with the same input files
and environment. To achieve this, Bastionary uses a deterministic build process. This means
that the build process is not random, but rather relies on a fixed set of input files,
a specific version of Bastionary and a specified environment.

## Zero- randomness

A zero-randomness build is a build that does not introduce any randomness into the build
process. In other words, a build that is deterministic and does not include any
random or non-deterministic elements.

## Verification

Verification is the process of confirming that a build is deterministic and zero-randomness.
This can be done through various means, such as using a cryptographic hash or digital
signature to ensure that the build output matches the expected output.

## Requirements

To achieve a reproducible build, the following requirements must be met:

*   **Deterministic build process**: The build process must be reproducible, meaning that
    anyone can recreate the build exactly with the same input files and environment.
*   **Zero-randomness**: The build process must not introduce any randomness, meaning
    that the build output must be the same every time the build is run.
*   **Pinning**: The build output must be pinned to a specific version of
    Bastionary and the input files.
*   **Timestamps**: Timestamps must be included in the build output to track the
    version of the build.
