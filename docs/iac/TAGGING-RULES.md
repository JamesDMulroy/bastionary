# TAGGING-RULES

## General Rules

*   All code and assets should be tagged with the following required tags:
    *   `env`: The environment where the code or asset is deployed or used (e.g., `prod`, `dev`, `stg`).
    *   `owner`: The person or team responsible for the code or asset (e.g., `john`, `team A`).
    *   `project`: The project name or ID (e.g., `project A`, `PRJ-001`).
    *   `cost-center`: The department or cost center where the project is managed (e.g., `finance`, `IT`).

## Enforcement

*   All new code and assets should be tagged with the required tags before being committed.
*   Code reviews and PRs should be verified for correct tagging before being merged.
*   CI/CD pipelines should be configured to automatically enforce tagging rules.
*   Manual checks should be performed on a regular basis to ensure adherence to tagging rules.
