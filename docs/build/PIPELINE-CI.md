# Pipeline Configuration for Bastionary

## CI Stages

Bastionary supports several stages in the CI pipeline:

* **Lint**: Run static code analysis using linters such as ESLint or JSLint.
* **Typecheck**: Run type checking using type checkers such as TypeScript or Flow.
* **Test**: Run unit tests and integration tests using test frameworks such as Jest or Mocha.
* **Build**: Build the project using a build tool such as Webpack or Babel.
* **Sign**: Sign the built artifacts using a signing tool such as Signtool or GnuPG.

## Per-PR vs Per-Merge Actions

Bastionary allows you to choose between two action modes:

* **Per-PR**: Run all stages on every pull request.
* **Per-Merge**: Run only the stages that have changed since the last merge.

## Cache Strategy

Bastionary supports various cache strategies to improve performance:

* **Cache stage results**: Cache the results of each stage to prevent redundant runs.
* **Cache artifacts**: Cache the artifacts produced by each stage to reduce build time.

## Parallel Sharding

Bastionary supports parallel execution of stages to improve performance:

* **Split stages into shards**: Split the stages into smaller chunks to run in parallel.
* **Run stages in parallel**: Run all stages in parallel to reduce overall build time.

## Example Configuration

Here is an example of a Bastionary configuration file:
```yaml
name: Build and Test

stages:
  - lint
  - typecheck
  - test
  - build
  - sign

per-pr: true
cache-strategy: cache-stage-results

parallel: true
shards: 4
This configuration file defines a pipeline with 5 stages, run on every pull request. The stages will be run in parallel, with 4 shards, and the results of each stage will be cached to prevent redundant runs.
