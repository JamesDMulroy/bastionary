# TOOLING-META-PKG

This is a template for the internal tooling packages of our organization.

## Overview

Our internal tooling packages are designed to be a centralized collection of reusable and maintainable code for our organization. This package serves as a meta-package for other tooling packages, defining the common structure and guidelines for all tools.

## Versioning Policy

This package follows the [Single Version Policy](https://semver.org/), where only the latest version of a tool is considered active and maintained.

## Refresh Strategy

All tooling packages in this directory will be updated and refactored according to the following schedule:

* Daily: Automatic update of dependencies and minor bug fixes.
* Weekly: Review and merge PRs from contributors.
* Monthly: Major updates and releases.

## Tooling Package Layout

All tooling packages should follow this layout:

* `src`: Source code of the tool.
* `tests`: Unit tests for the tool.
* `docs`: Documentation and guides for the tool.
* `examples`: Example usage and demo code for the tool.
* `CHANGELOG.md`: Change log for the tool.
* `README.md`: Brief description and installation instructions for the tool.
* `.gitignore`: Ignore file for the tool's gitignore.

Note: This template is subject to change as the organization's tooling needs evolve. Please refer to the [Organization's Wiki](https://ourorg.wiki.com) for more information.
