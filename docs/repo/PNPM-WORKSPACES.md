# PNPM

**Overview**
-----------

A package manager for Node.js.

**Advantages**
------------

*   **Fast and reliable**: PNPM is designed to be fast and efficient, with a focus on reliability and consistency.
*   **Easy to use**: PNPM has a simple and intuitive API, making it easy to manage dependencies for your project.
*   **Flexible**: PNPM supports both local and remote dependency resolution, allowing you to use it in a variety of environments.

**Peer Dependencies**
------------------

PNPM handles peer dependencies in a way that is consistent with the `package.json` format, where you can specify the required peer dependencies in the `dependencies` section of the package.json file.

**Override Policy**
----------------

PNPM follows the override policy of the `package.json` file. If you have a local override for a dependency in your project, PNPM will use that version instead of the one specified in the `package.json` file.

**Deduplication**
------------------

PNPM deduplicates dependencies by default, which can help reduce the size of your project's dependencies list and improve performance. This feature can be disabled using the `--no-dedupe` flag.

**Return the requested artifact**
------------------------------

*   `docs/repo/PNPM-WORKSPACES.md`: [PNPM Workspaces](docs/repo/PNPM-WORKSPACES.md)

Return of the PNPM Workspaces documentation.
