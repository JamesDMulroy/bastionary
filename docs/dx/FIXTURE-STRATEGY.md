# FIXTURE-STRATEGY-MD
================

## Fixture Data Layout

All fixture files must follow the same layout and naming convention.

### Naming Convention

- Each fixture file should start with a `*_fixture` suffix.
- Fixture filenames should be in the format `*_fixture-NAME.yml` or `*_fixture-NAME.json`.

### Scope

Fixtures are divided into two scope: Global and Local.

*   **Global:** Global fixtures are stored in `data/fixturedata/global` and are available across all tests.
*   **Local:** Local fixtures are stored in `data/fixturedata/local` and are available only within the specific test file.

### Parallel-Safe

Fixtures should not rely on any data that is generated while running tests in parallel.
