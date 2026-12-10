# NPM-Workspaces

## Overview

NPM-Workspaces is a tool for managing and organizing projects within a workspace. It provides a centralized location for storing and linking internal dependencies.

## Topology

NPM-Workspaces uses the following topology to store and link internal dependencies:

*   **Workspace root**: The root directory of the workspace.
*   **Package root**: The directory containing the `package.json` file.
*   **Package**: A single project within the workspace.
*   **Dependency**: A module or library that is used within a package.
*   **Linking**: A mechanism for linking a dependency from one package to another package.

## Internal-Dep Linking

Internal-dependencies are linked using the following mechanisms:

*   **Relative links**: Links are created using relative paths to the dependency's location within the workspace.
*   **Workspace-wide links**: Links are created using a workspace-wide path to the dependency's location.

## Hoisting Policy

The hoisting policy controls how dependencies are hoisted and linked within the workspace. The policy is based on the following rules:

*   **Hoist on**: Dependencies are hoisted and linked to the workspace root.
*   **Hoist off**: Dependencies are not hoisted and linked to the workspace root.

### Hoisting Policy Configuration

The hoisting policy can be configured using the following options:

*   **`hoist`**: Enable hoisting of dependencies.
*   **`hoistOff`**: Disable hoisting of dependencies.

### Configuration Example

The following is an example configuration for the hoisting policy:
hoist: true
hoistOff: false
