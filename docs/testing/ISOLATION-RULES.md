# Isolation Rules

### Overview

This section describes the rules for ensuring isolation in our testing environment. Isolation is critical in our testing environment as it ensures that each test suite runs independently without affecting other test suites.

### DB-per-Test

*   Each test suite runs with its own isolated database instance.
*   We use `docker` for easy isolation and cleanup.

### Test-Order Independence

*   We use a test suite ordering that is independent of the order in which individual tests are executed.
*   This is achieved using `test-order-independence` flag in `junit`.

### Parallel Sharding

*   For larger test suites, we use parallel sharding.
*   Each shard is isolated and runs independently, and we use `test-order-independence` flag in `junit` to ensure that tests within the shard also run independently.

### txn-rollback

*   We use a `txn-rollback` mechanism to ensure that tests do not leave any data in the isolated database instance.
*   This is critical to ensure that test results are consistent and reliable.
