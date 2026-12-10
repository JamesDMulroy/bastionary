# Feature Flagged Endpoints

## Overview

This document outlines the endpoints that are behind feature flags and who can call them, as well as their lifecycle to GA (General Availability).

### Endpoints

### `GET /api/endpoint1`

*   **Flag:** `featureFlag1`
*   **Can call by:** Anyone, authenticated or unauthenticated
*   **Lifecycle to GA:** Scheduled for GA in 6 weeks
*   **Description:** This endpoint returns a simple response with some data.

### `GET /api/endpoint2`

*   **Flag:** `featureFlag2`
*   **Can call by:** Only authenticated users
*   **Lifecycle to GA:** In review, no date set
*   **Description:** This endpoint returns more complex data and requires authentication.

### `GET /api/endpoint3`

*   **Flag:** `featureFlag3`
*   **Can call by:** Only admins
*   **Lifecycle to GA:** Scheduled for GA in 3 months
*   **Description:** This endpoint is for administrative purposes only and returns sensitive data.

### `POST /api/endpoint4`

*   **Flag:** `featureFlag4`
*   **Can call by:** Anyone, authenticated or unauthenticated
*   **Lifecycle to GA:** Already in GA
*   **Description:** This endpoint accepts POST requests and returns a response.

### `GET /api/endpoint5`

*   **Flag:** `featureFlag5`
*   **Can call by:** Only users with permission
*   **Lifecycle to GA:** In review, no date set
*   **Description:** This endpoint returns protected data and requires permission to access.
