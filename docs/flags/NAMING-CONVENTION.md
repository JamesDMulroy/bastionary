# NAMING-CONVENTION
================

## Overview
------------

This document outlines the naming conventions for artifacts, releases, and other project-specific resources within the `app Bastionary` project.

## Artifact Naming Patterns
-------------------------

The following naming patterns will be used for all artifacts created within this project:

*   **Kill Switches:** Prefix with `kill-`
*   **Experimental Releases:** Prefix with `exp_/`
*   **Release Builds:** Prefix with `release_`

## Uniqueness
--------------

All artifact names must be unique and not collide with any other existing names within the project or the broader ecosystem.

## Namespacing
--------------

Artifact names should follow the conventional namespace pattern, which includes the following components:

*   **Namespace (Prefix):** `artifacts/` or `src/` for code artifacts
*   **Module/Package Name:** A clear and descriptive name for the module or package
*   **Artifact Name:** A clear and descriptive name for the artifact
*   **Version:** If necessary, append the version number to the artifact name for tracking purposes

Example: `artifacts/kill-switch_/exp_/release_v1.0.0`
