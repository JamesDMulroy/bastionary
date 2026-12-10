# DEPRECATIONS

**Deprecation of APIs and Features**
================================

### Purpose

This document outlines the APIs and features that have been deprecated in Bastionary.

### API Deprecations

*   [**`GET /api/legacy`**](#GET-legacy): This endpoint has been replaced by [**`GET /api/v1`**](#GET-v1).
*   [**`POST /api/legacy`**](#POST-legacy): This endpoint has been replaced by [**`POST /api/v1`**](#POST-v1).
*   [**`GET /api/legacy/{id}`**](#GET-legacy-id): This endpoint has been replaced by [**`GET /api/v1/{id}`**](#GET-v1-id).

### Feature Deprecations

*   **Legacy Channel**: The legacy channel has been replaced by the [**`/api/v1`**](#v1) channel.
*   **Legacy Dashboard**: The legacy dashboard has been replaced by the [**`/api/v1`**](#v1) dashboard.
*   **Legacy Email**: The legacy email feature has been replaced by the [**`/api/v1/email`**](#v1-email) feature.
*   **Legacy Blog**: The legacy blog feature has been replaced by the [**`/api/v1/blog`**](#v1-blog) feature.

### Timeline

*   **2022-01-01**: Initial depreciation of legacy APIs and features.
*   **2023-01-01**: Final removal of legacy APIs and features.

### Notes

*   All legacy APIs and features will be completely removed on 2023-01-01.
*   Any usage of legacy APIs and features will be flagged as deprecated and will not work as expected.

### Resources

*   For more information on the new APIs and features, please refer to the [**`/api/v1`**](#v1) documentation.
