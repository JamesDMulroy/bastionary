**Bastionary**
================

## Monorepo

In a monorepo, the entire codebase is stored in a single repository.

### When to use a monorepo

*   When multiple projects are tightly coupled and share a high degree of interdependence.
*   When a project has a small codebase and a simple directory structure.
*   When you want to easily track and manage inter-project dependencies.

### When not to use a monorepo

*   When multiple projects have a large, disparate codebases.
*   When a project has a complex directory structure and many subdirectories.
*   When you want to easily separate and manage multiple, unrelated projects.

### Package Boundaries

*   Use a consistent directory structure for all projects within the monorepo.
*   Use subdirectories to group related projects or features.
*   Use package names that reflect the project or feature name.

### Sharing Rules

*   Share code between projects only when necessary and only through APIs or interfaces.
*   Use a consistent naming convention for shared code.
*   Use versioning or branching to manage conflicts between projects.
