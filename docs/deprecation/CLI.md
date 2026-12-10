# CLI
## Deprecation and Runtime Warnings

The CLI will display deprecation warnings for flags and commands that will be removed in future versions. To avoid these warnings, you can use the `--no-deprecation-warnings` flag, or upgrade your tool to the new version.

### Migration Tools

- **autoreplacement**: The new replacement tool is now the default and will be automatically called when the old tool is used. Use theประก `--no-autoreplacement` flag to use the old tool instead.

### Flags Deprecation

| Flag | Replacement | Description |
| --- | --- | --- |
| `-d` | `--dry-run` | Flag has been removed and replaced with `--dry-run` |
| `--verbose` | `--info` | Flag has been renamed to `--info` |

### Commands Deprecation

| Command | Replacement | Description |
| --- | --- | --- |
| `old-command` | `new-command` | Command has been renamed to `new-command` |

### Runtime Warnings

*   When a deprecated flag or command is used, a deprecation warning will be displayed.

### Migration Tools

*   The `autoreplacement` tool can be used to automatically replace deprecated flags and commands with the new ones.

### Upgrading

*   To avoid breaking changes, you can upgrade your tool to the latest version.

### Example

*   When using the old flag `-d`, use the new flag `--dry-run` instead:

    `bastionary --dry-run`
*   When using the old command `old-command`, use the new command `new-command` instead:

    `bastionary new-command`
