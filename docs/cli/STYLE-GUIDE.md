# Verb-Noun Command Naming Convention
In the Bastionary command-line interface, we follow the conventional verb-noun naming style for commands. This style involves using a verb that describes the action of the command, followed by a noun that represents the resource being acted upon.

## Example: `get users`

* `get` is the verb, and it describes the action of retrieving or fetching something.
* `users` is the noun, and it represents the resource being fetched (in this case, users).

## Exit Codes
To indicate that the command failed or was not successful, we use exit codes. These codes are usually non-zero and are used to communicate the status of the command.

## Flags
Flags are used to provide additional information or configuration to the command. They are optional and usually precede a `--` prefix. Here's an example:

### Flag Convention
Flags follow the `--` prefix and are used to configure the command or provide additional information. For example:

* `--json` is a flag that outputs the response in JSON format.
* `--help` is a flag that displays help information about the command.

## --json Flag
The `--json` flag is used to output the response in JSON format. This is useful for machine-readable output.

## --output Flag
The `--output` flag is used to specify the output format of the response. For example:

* `--output json` outputs the response in JSON format.
* `--output table` outputs the response in a table format.

## --help Flag
The `--help` flag is used to display help information about the command. This includes the command's description, usage examples, and options.

### Example
Here's an example of using the `get users` command with flags:

`get users --json --output table`

This would output the users list in a table format in JSON format.
