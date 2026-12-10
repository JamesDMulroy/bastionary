# Error Handling Documentation

## Error Categories

Bastionary provides a standardized way of handling errors and exceptions in the application. There are three main categories of errors:

1. **Fatal Errors**: These are errors that prevent the application from continuing to run. Examples include database connectivity issues, authentication failures, and system crashes.
2. **Non-Fatal Errors**: These are errors that do not prevent the application from continuing to run, but still require attention. Examples include user validation errors, caching issues, and API call failures.
3. **Info Errors**: These are informational errors that do not require immediate attention. Examples include logging of debug information, performance metrics, and system statistics.

## Retry Policy

Bastionary provides a retry mechanism for non-fatal errors. The retry policy is based on the following criteria:

* Maximum number of retries: 3
* Minimum delay between retries: 500ms
* Maximum delay between retries: 10s
* Jitter: 50% of the base delay

## User-Facing Error UX

Bastionary provides a standardized way of handling user-facing errors. The error UX is designed to provide clear and concise error messages that are easy to understand. The following error messages are used:

* Fatal Errors:
	+ "An unexpected error occurred. Please try again later."
* Non-Fatal Errors:
	+ "Error [error code]: [error message]. Please try again."
* Info Errors:
	+ "Info: [message]"

## Structured Logging

Bastionary logs errors and exceptions in a structured format. The logging format is based on the following fields:

* timestamp: ISO 8601 timestamp
* level: error level (fatal, non-fatal, info)
* category: error category (fatal, non-fatal, info)
* message: error message
* stacktrace: stacktrace of the error

## Sentry-Style Breadcrumb Capture

Bastionary captures breadcrumbs of the user's actions leading up to the error. This provides valuable information for debugging and analytics. The breadcrumb format is based on the following fields:

* timestamp: ISO 8601 timestamp
* type: user action type (click, submit, load)
* path: URL or action path
* params: parameters of the action

Example of a breadcrumb:
{
  "timestamp": "2023-02-16T14:30:00Z",
  "type": "CLICK",
  "path": "/users/123",
  "params": {
    "id": 123
  }
}
Note: This is just an example, the actual breadcrumb format may vary based on the application's requirements.
