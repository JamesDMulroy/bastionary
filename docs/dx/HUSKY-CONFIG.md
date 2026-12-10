Here is the requested Markdown documentation:

# Husky Configuration

## Husky Config File
The Husky config file is located at `docs/dx/HUSKY-CONFIG.md` and contains the configuration for the Husky tool.

## Config Parameters
The following prophets are accepted in the config file:

* `HOOK_CHAIN`: A list of hook commands to be run. Each hook should be separated by a semicolon.
* `FAIL_FAST`: Set to `false` to disable the fail-fast feature, which exits the process after the first hook failure.

### Config Parameters Example
Here's an example of what a basic config file might look like:

```yaml
HOOK_CHAIN: husky build, husky test, husky ci
FAIL_FAST: true

### Available Hooks
The following hooks are available to be used in the `HOOK_CHAIN` parameter:

* `husky build`: Builds the project using the configured build tool.
* `/resources/`husky test`: Runs the project's unit tests.
* `husky ci`: Runs the project's continuous integration script.

Note: The `husky test` hook will only run if the `TEST_COMMAND` environment variable is set. 

### Example Use Cases
Here are some example use cases:

ประก
You can use the `HOOK_CHAIN` parameter to run multiple hooks in sequence. For example, to build, test, and run the continuous integration script, you can use the following config:

```yaml
HOOK_CHAIN: husky build; husky test; husky ci
FAIL_FAST: true

This will first build the project, then run the unit tests, and finally run the continuous integration script. If any of these steps fail, the process will exit with a non-zero code.
