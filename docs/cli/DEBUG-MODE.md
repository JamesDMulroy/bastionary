`--- 
# DEBUG-MODE

## Overview

Debug mode is an optional mode that can be enabled in `bastionary` to generate verbose output and provide redaction-aware request logs.

## Usage

To enable debug mode, run `bastionary` with the `--debug` flag and optionally `--verbose` for increased verbosity.

### Command Line Example

`bastionary --debug --verbose`

### Configuration

You can also enable debug mode in the `config.json` file by setting the `debug` property to `true`.

### Request Log

When debug mode is enabled, `bastionary` will include additional information in the request log, such as the request body and headers.

### Pcap-Style Log

When debug mode is enabled, `bastionary` will also generate a pcap-style log that includes the request and response headers, as well as the request body.

### Redaction

In debug mode, `bastionary` will redact sensitive information from the request and response data, such as passwords and API keys.

### Disabling Debug Mode

To disable debug mode, simply remove the `--debug` flag from the command line or set the `debug` property to `false` in the `config.json` file.

## Artifact

`/tmp/bastionary-debug.log`
