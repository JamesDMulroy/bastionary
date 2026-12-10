# Bastionary

### Introduction

Bastionary is a tool for generating redactions of responses to certain sensitive information. It is a simple, easy-to-use tool for developers to redact sensitive information from responses.

### Redaction Filters

#### Supported Filters

* `pii`: Personal Identifiable Information (PII) filter for redacting personal identifiable information such as email addresses, phone numbers, etc.
* `log`: Log redaction filter for redacting log information such as IP addresses, timestamps, etc.

#### Response Field Redaction by Role

* `dev`: Redacts the response based on the current environment. If in development mode, it will redact all information. If in production mode, it will only redact PII information.

#### Dev-Mode Redaction Toggle

* `--dev-mode`: Toggle to switch between development and production mode. If set to true, all information will be redacted, including log information. If set to false, only PII information will be redacted.

### Example Use Cases

* To redact all information in development mode, use the following command: `--dev-mode=true`
* To redact only PII information in production mode, use the following command: `--dev-mode=false`
