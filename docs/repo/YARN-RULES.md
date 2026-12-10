# Yarn Rules
================

Yarn is a package manager for your project. Here are some key differences between Yarn and the traditional `node_modules` directory.

### Yarn vs Classic `node_modules`

|  | Yarn Classic | Yarn |
| --- | --- | --- |
| File Location | `node_modules/` | `node_modules/` (or other custom locations) |
| Package Cache | `~/.yarn/cache/` | `~/.yarn/cache/` |
| Dependency Resolution | Synchronous | Asynchronous |
| Plugin Support | Limited | Full support for plugins |
| Performance | Slower | Faster |

### .yarnrc

The `.yarnrc` file is used to configure Yarn. It's similar to the `package.json` file, but for Yarn itself. You can customize Yarn's behavior by creating a `.yarnrc` file in the root of your project.

### Plug'n'Play

Yarn's Plug'n'Play feature allows you to load dependencies as needed, instead of loading them all at once. This can improve performance by reducing the number of dependencies that need to be loaded.

### Immutability

Yarn's `yarn lock` file ensures that the state of your project is immutable, making it easier to collaborate and reproduce builds. This feature is similar to Git's concept of an immutable log.

Note: The above information is a summary of the key differences between Yarn and the traditional `node_modules` directory.
