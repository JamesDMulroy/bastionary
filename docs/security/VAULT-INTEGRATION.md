**Vault Integration**
================

### Overview

This section outlines the process for integrating Bastion with Vault. This integration allows for secure storage and retrieval of sensitive application data.

### At Boot

When running Bastion, it can fetch secrets from Vault at the boot sequence. This approach ensures that all secrets are available and can be used for initialization and startup tasks. The following command can be used to enable this behavior:

```bash
bastion secrets-fetch --vault-addr=VAULT_ADDR

### At Runtime

To fetch secrets at runtime, a `SECRET_FETCHER` environment variable can be set to the name of the fetcher to use. For example, to use the `VAULT` fetcher, you can set the following environment variable:

```bash
export SECRET_FETCHER=VAULT

### Fallback

If the `SECRET_FETCHER` environment variable is not set, Bastion will use a default fetcher. This default fetcher is used for local development and testing purposes. It stores secret values in an in-memory key-value store. While this approach is convenient for development, it should not be used for production environments.

### Monitoring

When using Vault, you can monitor the secrets fetched from Vault using the following API endpoints:

* `/bastion/secrets/fetched`
* `/bastion/secrets/fetched/all`

These endpoints provide a list of all fetched secrets and their corresponding values. This information can be useful for debugging and monitoring purposes.

### Configuration

To configure the Vault integration, you can use the following configuration options:

* `VAULT_ADDR`: The address of the Vault server.
* `VAULT_SKIP_TOKEN`: The path to the token file for the Vault server.
* `VAULT_ROLE`: The role to use for the Vault server.

### Examples

Here is an example of using the prophets fetcher with Vault:

```bash
bastion secrets-fetch --vault-addr=VAULT_ADDR --vault-role=ROLE

You can also use the `SECRET_FETCHER` environment variable to enable the prophets fetcher:

```bash
export SECRET_FETCHER=VAULT
export VAULT_ADDR=VAULT_ADDR
export VAULT_SKIP_TOKEN=VAULT_TOKEN
export VAULT_ROLE=VAULT_ROLE
