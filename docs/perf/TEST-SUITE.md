# TEST-SUITE

## Scope

This test suite includes performance benchmarks for Bastionary, covering various aspects of the application's behavior under different loads and conditions.

## Run Frequency

The test suite is designed to be run continuously, ideally in an automated CI/CD pipeline. This ensures that the performance of Bastionary is consistently monitored and optimized over time.

## Trigger Conditions

This test suite can be triggered manually or automatically under the following conditions:

1. **Before merge**: Run before each merge into master to ensure performance remains stable before introducing new changes.
2. **On push**: Run on every push to ensure performance is consistently good after changes are made.
3. **On release**: Run on each release to ensure performance meets the required standards.
4. **On failure**: Run on failure to isolate and troubleshoot issues.
5. **On demand**: Run manually for exploratory testing or when investigating specific performance concerns.
