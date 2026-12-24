# CLI reference

The installed command is `bastionary`. This is an inventory of
registrations in [the CLI](../cli/bastionary_cli/main.py), not a runbook
for accounts or production providers.

| Command | Purpose |
| --- | --- |
| `version` | Print CLI version |
| `init` | Initialize client configuration |
| `status` | Show configured client status |
| `commands [PREFIX]` | List recognized command names, optionally filtered |
| `exec` | Invoke a named command |
| `providers list` | Display providers |
| `providers set-default` | Set a provider preference |
| `login`, `logout`, `whoami` | Account-related commands (not covered here) |

### bastionary init

`--api-url` overrides the configured base URL; `--skip-login` omits the
login step when initializing. Use isolated fixtures for contributor tests.

### bastionary status

Displays status for the configured client. Seeing the command in the CLI
does not prove a particular server or integration is reachable.

### bastionary exec

Takes a command name and accepts JSON input with `--params` (`-p`).
Native provider actions are intentionally outside this guide.
