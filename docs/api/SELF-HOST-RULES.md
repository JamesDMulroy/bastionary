## API Differences: Self-Hosted vs Cloud
### Overview

The following document outlines the differences in API behavior between self-hosted and cloud instances of Bastionary.

### API Endpoints

*   **Authentication and Authorization**: The self-hosted API uses a JWT-based authentication mechanism, while the cloud API uses an API key.
*   **API Key Management**: In self-hosted instances, API keys can be managed through the web interface. In cloud instances, API keys are managed through the API itself.
*   **Rate Limiting**: Self-hosted instances have the ability to apply custom rate limiting rules. Cloud instances have pre-configured rate limits that can be adjusted by Support.
*   **Custom Hooks**: Self-hosted instances allow for custom hooks to be installed and managed. Cloud instances have pre-configured hooks that can be adjusted by Support.

### API Documentation

*   **Versioning**: Self-hosted instances use a versioned API endpoint scheme (e.g., `/api/v1/`). Cloud instances use a non-versioned endpoint scheme (e.g., `/api/`).
*   **Error Handling**: Self-hosted instances return more detailed error messages. Cloud instances return standardized error messages.
*   **Feature Toggle**: Self-hosted instances allow for feature toggling through the web interface. Cloud instances allow for feature toggling through the API itself.

### API Request and Response Format

*   **Serialization**: Self-hosted instances use a more verbose request and response format. Cloud instances use a more concise format.
*   **Request Method**: Self-hosted instances support more request methods (e.g., `PATCH` for updates). Cloud instances support the standard HTTP methods (e.g., `GET`, `POST`, `PUT`, `DELETE`).

### Security

*   **SSL**: Self-hosted instances require SSL to be installed on the host machine. Cloud instances use SSL by default.
*   **CORS**: Self-hosted instances must be configured to enable CORS. Cloud instances have CORS enabled by default.

### Additional Features

*   **Analytics**: Self-hosted instances allow for custom analytics configurations. Cloud instances have pre-configured analytics that can be adjusted by Support.
*   **Webhooks**: Self-hosted instances allow for custom webhooks to be configured. Cloud instances have pre-configured webhooks that can be adjusted by Support.

### Notes

*   Some features may not be available in self-hosted instances.
*   Some features may not be available in cloud instances.
*   This document is not exhaustive and may be subject to change.
