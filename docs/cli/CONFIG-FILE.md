# CONFIG-FILE.md

## XDG Paths

Bastionary uses the XDG (XDG_ variables) for storing its configuration file and other configuration files. These variables are:

* `XDG_CONFIG_HOME`: the directory where Bastionary stores its configuration file.
* `XDG_DATA_HOME`: the directory where Bastionary stores its secret data files.

Bastionary will use these variables for storing and loading configuration files and data files. If these variables are not set, Bastionary will use the default directories.

## Env-Var Override

You can override the XDG paths by setting the following environment variables:

* `BASTIONARY_CONFIG_FILE`: the path to the configuration file.
* `BASTIONARY_DATA_FILE`: the path to the secret data file.

## Profile System

Bastionary uses a profile system to manage different configurations. You can specify a profile name when running Bastionary using the `-p` or `--profile` flag. The profile will be stored in a subdirectory of the XDG_CONFIG_HOME directory.

## Secret-Handling

Bastionary stores sensitive information such as API keys and passwords in secret data files. These files are stored in the XDG_DATA_HOME directory. You can override the secret data file by setting the `BASTIONARY_DATA_FILE` environment variable.

Example:
```bash
bastionary -p my-profile
This will load the configuration file from `~/.config/bastionary/my-profile.conf` and the secret data file from `~/.config/bastionary/my-profile-data.json`.
