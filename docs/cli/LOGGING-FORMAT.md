# LOGGING-CONFIGURATION

## Default Configuration

The default logging configuration for the `bastionary` command line tool is set to `INFO` verbosity level.

## Verbosity Level

The verbosity level can be set to one of the following:

* `DEBUG`
* `INFO`
* `WARNING`
* `ERROR`
* `CRITICAL`

## JSON Log Mode

By default, logs are written in the standard log format. However, you can enable JSON log mode using the `--json` flag. This will output logs in the following format:
```json
{
    "timestamp": "<timestamp>",
    "level": "<level>",
    "message": "<message>"
}
## Log to File

You can log to a file instead of the standard output by using the `--log-to-file` flag. This will write logs toประก the specified file.

## Sensitive Data Redaction

By default, sensitive data is not redacted. However, you can enable redaction of sensitive data using the `--redact-sensitive-data` flag. This will redact sensitive data from logs, including:
* API keys
* Passwords
* Secret keys
* IP addresses
* Email addresses
