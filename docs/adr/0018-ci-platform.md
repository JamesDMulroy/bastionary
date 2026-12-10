# App: Bastionary

## Artifact: docs/adr/0018-ci-platform.md

## Contents of docs/adr/0018-ci-platform.md

*   **Title:** ADR 18 - Choosing a CI/CD platform to integrate with

*   **Status:** Accepted

*   **Status Date:** 2023-02-20

*   **Decision:** We will use a self-hosted CI/CD platform for our build and deployment process

*   **Context:** Currently, we are using a third-party CI/CD service which has its limitations in terms of parallelism and customizability

*   **Decision Criteria:**

    *   **We** want to have more control over the CI/CD process

    *   **We** want to have more flexibility with regards to the number of concurrent builds

    *   **We** don't want to have costs associated with the use of a third-party service

*   **Options:**

    *   **Self-hosted CI/CD service:**

        +   **Pros:** More control over the process, more flexibility, and no costs associated with using a third-party service

        +   **Cons:** Higher upfront costs for infrastructure and maintenance

    *   **Third-party CI/CD service:**

        +   **Pros:** Lower upfront costs, scalability and reliability

        +   **Cons:** Limited control over the process, limited flexibility, and associated costs

*   **Conclusion:** Based on the decision criteria, a self-hosted CI/CD service is the best option for our build and deployment process

*   **Solution:** We will use Buildkite for our self-hosted CI/CD service

*   **Rationale:** Buildkite provides a high degree of customizability and flexibility, and is more scalable than GitHub Actions and CircleCI. It also has no associated costs.
