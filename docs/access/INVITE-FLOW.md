# INVITE-FLOW

### Overview

This document outlines the invitation flow used by the Bastionary application.

### Flow Description

The invitation flow allows users to create a new user and assign them a role within the system.

### Steps

#### Step 1: Create New User

*   The user initiates the creation of a new user through the `/v1/app/invite` endpoint.
*   The request is sent with a JSON payload containing the user's `username` and `email`.

#### Step 2: SCIM Provisioning

*   The API creates a new user in the underlying SCIM system using the `username` and `email` provided in the request.
*   The SCIM system generates a unique `externalId` for the newly created user.

#### Step 3: Invite Token Generation

*   The API generates a unique `inviteToken` and stores it in the database.
*   The `inviteToken` is sent back to the user in the response.

#### Step 4: User Acceptance

*   The invited user is sent an email with a link to accept the invitation.
*   The link contains the `inviteToken` generated in Step 3.
*   When the user clicks on the link, the `inviteToken` is verified.
*   If verified, the API updates the user's status to "accepted" and generates a new SCIM user resource with the `inviteToken` as the `externalId`.

#### Step 5: Merge with Pre-Existing User

*   If the user already exists in the SCIM system, the API merges the pre-existing user with the newly created SCIM user resource.
*   The API updates the pre-existing user's `externalId` with the `inviteToken`.

### API Endpoints

| Endpoint | Method | Description |
| --- | --- | --- |
| `/v1/app/invite` | `POST` | Create a new user and generate an invitation token |
| `/v1/app/accept-invite` | `POST` | Accept the invitation with the provided `inviteToken` |

### Error Responses

| Status Code | Error Message |
| --- | --- |
| `400` | Invalid request payload |
| `401` | Invalid `inviteToken` |
| `409` | User already exists in SCIM system |

### API Request Payload

| Field | Description | Type |
| --- | --- | --- |
| `username` | User username | `string` |
| `email` | User email | `string` |
| `inviteToken` | Invitation token | `string` |

### API Response Payload

| Field | Description | Type |
| --- | --- | --- |
| `inviteToken` | Invitation token | `string` |
| `externalId` | Unique identifier for the SCIM user resource | `string` |
