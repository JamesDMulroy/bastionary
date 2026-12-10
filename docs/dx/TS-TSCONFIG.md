# TS Config

## Overview

The `tsconfig.json` file contains configuration settings for the TypeScript compiler.

### tsconfig.json

```json
{
  "compilerOptions": {
    "outDir": "dist/js",
    "outFile": "dist/bundled.js",
    "sourceMap": false
  },
  "paths": {
    "dist/bastion-core": "src/bastion-core"
  }
}

### Docs

See the [tsconfig.json documentation](https://code.visualize.ch/tsconfig) for more information on configuration options.

### Baseline

The `baseline` directory contains the initial source code for the Bastion app.

### Lib

The `lib` directory contains additional libraries required by the app.

### Targets

The `targets` directory contains build targets for the app.

### Source Maps

The `source maps` directory contains compiled source maps for the app.

Note: This is an excerpt from the `tsconfig.json` file and may not be a complete configuration file.
