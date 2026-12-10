`# SAST Configuration

This document outlines the configuration settings for the Static Application Security Testing (SAST) tool.

## Severity Levels

The following severity levels are used to determine the severity of a finding:

*   **Critical**: The finding is critical and should be addressed immediately.
*   **High**: The finding is high and should be addressed as soon as possible.
*   **Medium**: The finding is medium and should be addressed in the next iteration.
*   **Low**: The finding is low and can be ignored.

## Fix or Suppress Policy

The following fix or suppress policy is used to determine how findings are handled:

*   **Fix**: The finding should be fixed as soon as possible.
*   **Suppress**: The finding can be suppressed and ignored.

## SAST Tool Configuration

### Severity Gating

The severity gating configuration allows you to filter out low severity findings.

*   `severity_threshold`: 3 (only show findings with a severity level of 3 or higher)

### Static Analysis Configuration

The static analysis configuration allows you to select which codebases to analyze.

*   `codebases`:
    + `codebases`:
        - `node_modules`: `false`
        - `node_modules/.bin`: `false`
        - `node_modules/..`: `true`
        - `node_modules`: `true`
        - `src`: `true`
        - `src/`: `true`
        - `src/**`: `true`
        - `src/**/*`: `true`
        - `src/**/*.ts`: `true`
        - `src/**/*.js`: `true`
        - `src/**/*.json`: `true`
        - `src/**/*.yaml`: `true`

### SAST Tool Options

The SAST tool options allow you to configure various settings.

*   `ignore_directories`: `['node_modules/**', 'node_modules/.bin', 'dist', 'public']`
*   `ignore_files`: `['*.yaml', '*.json']`
*   `ignore_functions`: `['console.log']`

### SAST Tool Configuration File

The SAST tool configuration file is located at `.sast/sast.config.json`.

## Example SAST Configuration

An example of a SAST configuration file is as follows:

{
  "sast": {
    "severity_threshold": 3,
    "codebases": {
      "node_modules": false,
      "node_modules/.bin": false,
      "node_modules/..": true,
      "node_modules": true,
      "src": true,
      "src/": true,
      "src/**": true,
      "src/**/*": true,
      "src/**/*.ts": true,
      "src/**/*.js": true,
      "src/**/*.json": true,
      "src/**/*.yaml": true
    },
    "ignore_directories": [
      "node_modules/**",
      "node_modules/.bin",
      "dist",
      "public"
    ],
    "ignore_files": [
      "*.yaml",
      "*.json"
    ],
    "ignore_functions": [
      "console.log"
    ]
  }
}

Note: This configuration file is an example and may need to be adjusted based on your project's specific requirements.
