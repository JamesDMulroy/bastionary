# MIGRATION GUIDE

## Breaking Changes

- **API Version 1 to Version 2**: 
  * `api/v1/clients/{clientName}` endpoint is deprecated and will be removed with the release of API Version 2.
  * All new clients must use the `api/v2/clients/{clientName}` endpoint.

  ### Replacement API

  | API Endpoint | Request Method | Request Body | Response Body |
  | --- | --- | --- | --- |
  | `api/v2/clients/{clientName}` | GET, POST, PUT, DELETE | - | - |

  ### Migration Script

  No script is required for this migration as it is a simple API endpoint change.

  ### Deprecation Timeline

  * API Version 1 will be available until API Version 2 is released.
  * API Version 1 will be removed 30 days after API Version 2 is released.
