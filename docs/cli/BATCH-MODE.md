Here is the requested artifact:
# BATCH-MODE

This feature enables the use of batch mode for the API client.
## Usage

To use batch mode, simply pass the `--batch` flag to the client executable.

## Example

```bash
app-bastionary --batch /path/to/input.json

## JSON-Lines Streaming I/O

When using batch mode, the client will output the results as JSON lines. This allows for easy piping of the output to other tools or scripts.

## Partial-Failure Semantics

If any part of the batch fails, the client will exit with a non-zero status code. The output will still contain the results of the successful operations.

## Example Output

```json
{
  "operation1": {
    "status": "success"
  },
  "operation2": {
    "status": "success"
  },
  "operation3": {
    "status": "error",
    "message": "something went wrong"
  }
}

In this example, operation3 failed with an error message, while operations 1 and 2 succeeded.
