# Artifact: ES6 Module Vocabulary System (Bastionary)

## Documentation

### Module Format

The module format is used to define a module in the vocabulary system. It consists of two files:

* `index.d.ts`: The TypeScript declaration file.
* `index.js`: The JavaScript implementation file.

### Dual-Publish Strategy

The dual-publish strategy allows you to publish the same module to both the browser and Node.js environments using a single configuration.

### Configuration

* `name`: The name of the module.
* `version`: The version of the module.
* `description`: A short description of the module.
* `main`: The entry point of the module.
* `browser`: The browser-specific configuration.
* `node`: The Node.js-specific configuration.

### Node + Browser Parity

To achieve parity between the Node.js and browser environments, the following configurations are supported:

* `main`: The entry point of the module is the same in both environments.
* `browser`: The browser-specific configuration is ignored in Node.js.
* `node`: The Node.js-specific configuration is ignored in the browser.
* `type-checking`: Type checking is enabled in both environments.

### Example

```json
{
  "name": "example-module",
  "version": "1.0.0",
  "description": "This is an example module.",
  "main": "index.js",
  "browser": {
    "entry": "index.js"
  },
  "node": {
    "entry": "index.node.js"
  },
  "type-checking": true
}

### Commit Message

`feat: add module format and dual-publish strategy`
