# Cookbook Versioning

## Breaking Change Rule

When making changes to the cookbook, we follow a strict policy to ensure that changes are carefully reviewed and validated before being merged into the main repository. This policy is in place to avoid breaking changes that may cause issues with the cookbook's functionality or compatibility.

## Versioning

The cookbook follows a semantic versioning system. Each version of the cookbook represents a point in time where the codebase has been changed. The main goal of versioning is to ensure that each change made to the cookbook is properly documented and communicated to users.

### Parallel Versioning

When multiple versions of the cookbook are being worked on in parallel, we follow a strict policy to ensure that changes are properly isolated and reviewed before being merged into the main repository.

### Version History

Each version of the cookbook is stored in a separate branch in the main repository. The version history is as follows:

* `main` branch: The main branch represents the latest version of the cookbook.
* `feature/*` branches: Feature branches are used for development of new features. Each feature branch is a copy of the main branch at a specific point in time.
* `fix/*` branches: Fix branches are used for bug fixes. Each fix branch is a copy of the main branch at a specific point in time.
* `release/*` branches: Release branches are used for releases of the cookbook. Each release branch is a copy of the main branch at a specific point in time.

When a new version of the cookbook is released, a new `release/*` branch is created and a tag is added to the main repository. The new `release/*` branch is merged into the main branch, and the tag is used to track changes made to the main branch.

### Version Format

The version format is as follows:

* `v1.0.0`: A minor release.
* `v1.0.0-beta.1`: A pre-release.
* `v1.0.0-alpha.1`: An alpha release.

The version format is used to indicate the level of maturity of the cookbook. The version format is as follows:

* `v1.0.0`: A stable release.
* `v1.0.0-beta.1`: A pre-release.
* `v1.0.0-alpha.1`: An alpha release.

When making changes to the cookbook, the following rules apply:

* If a breaking change is made, a new version of the cookbook must be released.
* If a new feature is added, a new version of the cookbook must be released.
* If a bug is fixed, no new version of the cookbook must be released.
