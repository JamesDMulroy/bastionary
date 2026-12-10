Here is the requested artifact in Markdown format:

# PEP 581 - Publish PyPI packages with GPG signatures

## Status

This document outlines the steps to publish Python packages on PyPI with GPG signatures.

## Overview

This specification outlines the process of signing Python packages on PyPI with GPG (GNUPG) signatures, which adds an extra layer of security to the distribution process.

## Requirements

*   **pyroma**: PyPI's Python package metadata specification implementation (>= 1.5.0)
*   **build**: Build system to create distribution files (e.g., pip and wheel)
*   **test-pypi**: Test PyPI client (>= 10.5.0)

## Steps

1.  **Create a new distribution package**

    *   Install `pyroma`: `pip install pyroma`
    *   `pyroma generate <package_name>`

    **Note**: The `pyroma` command should be run with administrative privileges.

2.  **Create a new GPG key and add it to your PyPI account**

    *   Follow the instructions on the official PyPI documentation to create a new GPG key and add it to your account: <https://pip.readthedocs.io/en/latest/develop.html#signing>
*   **Generate and upload GPG key to PyPI**

    **Note**: You need to upload your GPG key to PyPI for signing.

3.  **Configure your build system**

    *   Set the `signing_key` and `signing_passphrase` in your PyPI configuration file (`~/.pypirc` or `~/.pydistutils.cfg`).

4.  **Sign your package with GPG**

    *   Run the build command with `--sign` option: `python setup.py bdist_wheel --sign`

5.  **Upload your package to PyPI**

    *   Run the upload command with `--force-python-version` option: `pip install twine --upgrade`
    *   `twine upload --force-python-version <package_name>`

    **Note**: The `twine` command should be run with administrative privileges.

6.  **Verify the signature on PyPI**

    *   Check the package's details on PyPI to ensure the signature is present.

## References

*   <https://pip.pypa.org/reference/index.html#signing>

## Changes

*   This document was updated on <date> to reflect the new GPG signing process on PyPI.

## Release History

*   Initial version: <date>
