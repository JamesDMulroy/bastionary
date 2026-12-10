# DAST-CONFIG.md

## Dynamic Analysis Tool
### Scan Cadence

The DAST (Dynamic Application Security Testing) tool scans the application at a specific cadence. The cadence defines the rate at which the scanner will send requests to the application.

### Environment

The following environment variables are recommended to be set to configure the DAST tool:

* `DAST_URL`: the base URL of the application
* `DAST_DELAY`: the delay between requests in seconds
* `DAST_THREADS`: the number of concurrent threads to use for the scan
* `DAST_LOG_LEVEL`: the log level to use for the scan

### Auth Handling

The DAST tool supports the following authentication methods:

* Basic Authentication
* Bearer Token

To use Basic Authentication, you need to set the following environment variables:

* `DAST_BASIC_AUTH_USERNAME`
* `DAST_BASIC_AUTH_PASSWORD`

To use Bearer Token, you need to set the following environment variable:

* `DAST_BEARER_TOKEN`

### Finding Triage

The DAST tool will generate a triage report after the scan is completed. The report will contain the following information:

* Vulnerabilities found
* Errors encountered during the scan
* Time taken to complete the scan

Please note that the triage report is generated in the following format: `dast_triage_report_{scan_id}.txt`
