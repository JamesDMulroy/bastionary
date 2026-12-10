**Promotion Gates**
================

### Overview

Promotion gates are used to manage and track the movement of artifacts from one environment to another. This document outlines the process and configuration for promotion gates in the `dev`, `staging`, and `prod` environments.

### Configuration

#### Environment Configuration

| Environment | Gate Type | Configuration |
| --- | --- | --- |
| dev | manual | None |
| staging | semi-automatic | Jenkinsfile with `promoted-to-production` step |
| prod | automated | Jenkinsfile with `promoted-to-production` step |

#### Promotion Gate Process

1.  **Manual Review**
    *   In `dev` environment, artifacts are manually reviewed and approved before promotion.
2.  **Semi-Automatic Promotion**
    *   In `staging` environment, a Jenkinsfile with a `promoted-to-staging` step is used to automate the promotion of artifacts.
3.  **Automatic Promotion**
    *   In `prod` environment, a Jenkinsfile with a `promoted-to-production` step is used to automate the promotion of artifacts.

### Rollback Process

In case of a promotion failure or rollbacks, the following steps are taken:

1.  **Manual Rollback**
    *   In `staging` and `prod` environments, a manual rollback process is followed.
2.  **Automated Rollback**
    *   In `prod` environment, an automated rollback process is used to revert changes.

### Example Use Cases

*   Promotion from `dev` to `staging`:
    +  Manually review and approve artifacts in `dev` environment.
    +  Run `promoted-to-staging` step in Jenkinsfile in `staging` environment.
*   Promotion from `staging` to `prod`:
    +  Run `promoted-to-production` step in Jenkinsfile in `prod` environment.
*   Rollback from `staging` to `dev`:
    +  Manually roll back changes in `staging` environment.
*   Rollback from `prod` to `staging`:
    +  Run `promoted-to-staging` step in Jenkinsfile in `staging` environment and manually review changes.
