**ERROR-TRACE-PATTERN.md**

# Error Trace Pattern
================

## Overview

Error Trace Pattern is a feature that helps in debugging by providing information about the error that occurred in the application. The feature logs the error message, stack trace and other relevant details in the console and in the error UI.

## Request

When an error occurs in the application, the following information is logged in the console and displayed in the error UI:

* Error message
* Stack trace
* Timestamp
* Error level

### Error Message

The error message is a plain text string that describes the error that occurred. This is logged in the console and in the error UI.

### Stack Trace

The stack trace is a list of function calls that led to the error. This is logged in the console and in the error UI.

### Timestamp

The timestamp is the time when the error occurred. This is logged in the console and in the error UI.

### Error Level

The error level is the severity of the error, which can be one of the following:

* Error
* Warn
* Debug

### Example Use Case

Suppose an error occurs in the login function of the application. The error message, stack trace, timestamp and error level are logged in the console and in the error UI.

### Error UI

The error UI displays the following information:

* Error message
* Stack trace
* Timestamp
* Error level

### Copy Button

A copy button is provided in the error UI to copy the error message, stack trace and other relevant details to the clipboard for further investigation.

### Support Link

A support link is provided in the error UI to contact the support team for assistance.

### Handoff Link

A handoff link is provided in the error UI to hand off the error to the development team for further investigation.
