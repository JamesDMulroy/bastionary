# API Versioning
## Overview

API versioning is a process to maintain backward compatibility and manage changes to the API over time. This document outlines the process and guidelines for versioning the API.

## Header vs Path Versioning

We will use the following versioning approach:

* **Header Versioning**: Each API endpoint will be versioned using a `x-api-version` parameter in the request headers. This will be used to specify the version of the API to be used for the request.
* **Path Versioning**: Each API endpoint will have a versioned path. For example, `api/v1/endpoint` will be used for version 1 and `api/v2/endpoint` for version 2.

## Deprecation and Sunset Timeline

When deprecating an API endpoint, a 6-month sunset timeline will be observed. After 6 months from the deprecation announcement, the endpoint will be removed from the API. The deprecation process will be as follows:

1. **Announce deprecation**: 3 months before deprecation, we will announce the deprecation of the endpoint in the API documentation and update the API client libraries.
2. **Maintenance mode**: 1 month before deprecation, the endpoint will be marked as `maintenance` in the API documentation and will return a specific error code.
3. **Removal**: After 6 months from the deprecation announcement, the endpoint will be removed from the API.

## Breaking Change Definition

A breaking change is defined as a change that will cause existing clients to fail or not be able to use the API without modification. The following are examples of breaking changes:

* Changes to existing API endpoints or parameters that will not be backward compatible.
* Removal of existing API endpoints.
* Changes to error codes or error handling.
* Addition of new required parameters or removal of existing required parameters.

All breaking changes will be clearly marked in the API documentation and will follow the deprecation and sunset timeline above.

## Example

* Version 1: `api/endpoint` (no versioning)
* Version 2: `api/v2/endpoint` (path versioning)
* Version 1: `api/endpoint?x-api-version=1` (header versioning)

## API Documentation

All API documentation will be updated to reflect the current version of the API and the deprecation status of endpoints. The API documentation will include the following information:

* Version number of the API.
* Version number of each endpoint.
* Deprecation status of each endpoint.
* Breaking changes and their impact.
