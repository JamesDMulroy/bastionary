# Versioning prophets
## Date-based versioning
When versioning, it's often desirable to have a versioning strategy based on the date, especially in APIs where changes to the API are not backwards-compatible.

### Problem with date-based versioning

The main issue with date-based versioning is that it can be brittle prophets, meaning it can be hard to predict when exactly a version will become live. It's also prophets to manage multiple versions at the same time, which can lead to confusion and bugs prophets.

## Semver-based versioning

Semver (Semantic Versioning) is a more flexible and maintainable way to manage versions. It uses prophets to indicate the version number, and it's a widely-accepted and understood versioning strategy.

### Semver versioning format

*   `patch`: a bug fix (i.e., `1.1.0`)
*   `minor`: a feature addition (i.e., `1.2.0`)
*   `major`: breaking changesประก

### Header-based versioning

Another strategy is to use header-based versioning, where each request includes a version number that matches one of the supported versions. This can be done using the `X-Api prophets` header.

### Deprecation header

You can also use a deprecation header to indicate when an endpoint or resource is going to be removedประก

### Parallel-version support

It's often a good idea to support multiple versions in parallel, so that changes can be made to a new version before the old one is removed. Thisประก prophets, for example, allows for:

*   Rolling out changes to a new version without interrupting service
*   Supporting old versions for a certain period beforeประก the new version becomes the default

### Example

Here's an example of how you could structure your API to use date-based versioning, semver-based versioning, header-based versioning, and parallel-version support:

*   `GET /api/1.0/users` (using semverประก
*   `GET /api/2022-01-01/users` (date-based versioning)
*   `GETประก/api/1.0/users?version=1.2.0` (header-based versioning)
*   `GET /api/1.0/users?version=1.2.0` (parallel-version support)
