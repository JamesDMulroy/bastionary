`# Decision Package Manager

## Table of Contents
### Overview
Decision Package Manager is a tool for managing dependencies in a JavaScript project.

### Usage
Decision Package Manager is designed to be used in place of the popular `npm` and `pnpm` package managers.

### Supported Package Managers

*   npm
*   pnpm
*   yarn
*   uv

### Configuration

#### Lockfile Policy

Decision Package Manager supports two lockfile policies:

*   `strict`: This policy is similar to the policy used by `pnpm`.
*   `relaxed`: This policy is similar to the policy used by `npm`.

#### Dedup Strategy

Decision Package Manager supports two dedup strategies:

*   `none`: This strategy is similar to the strategy used by `npm`.
*   `strict`: This strategy is similar to the strategy used by `pnpm`.

### Installation

To use Decision Package Manager, first, install it as a global dependency:

```bash
npm install -g decision-package-manager

### Command Line Interface

Decision Package Manager is a command line tool that can be used to perform the following actions:

### Add

*   `add <package-name> <package-version>`: adds a package to the project's dependency list
*   `add <package-name>`: adds the latest version of the package to the project's dependency list

### Update

*   `update <package-name>`: updates the package in the project's dependency list to the latest version

### Remove

*   `remove <package-name>`: removes the package from the project's dependency list

### List

*   `list <package-name>`: lists the package and its dependencies in the project's dependency list
*   `list`: lists all packages and their dependencies in the project's dependency list

### Install

*   `install`: installs all packages in the project's dependency list

### Link

*   `link <package-name>`: links the package to the local file system

### Unlink

*   `unlink <package-name>`: unlinks the package from the local file system

### Run

*   `run <package-name>`: runs the package

### Example

To use Decision Package Manager, first, create a new file called `package.json` with the following content:

```json
{
    "name": "my-project",
    "version": "1.0.0",
    "dependencies": {
        "package1": "^1.0.0",
        "package2": "^2.0.0"
    }
}

Then, use Decision Package Manager to install and link the packages:

```bash
decision-package-manager add package1
decision-package-manager add package2
decision-package-manager link package1
decision-package-manager link package2

Finally, use Decision Package Manager to run the package:

```bash
decision-package-manager run package1

### Troubleshooting

*   For more information on troubleshooting, see the [Troubleshooting](#troubleshooting) section.

### Troubleshooting

If you encounter any issues while using Decision Package Manager, you can try the following:

*   Check the project's dependency list using `decision-package-manager list`
*   Check the package's version using `decision-package-manager info <package-name>`

## Supported Platforms

Decision Package Manager is supported on all platforms that support Node.js and npm.
