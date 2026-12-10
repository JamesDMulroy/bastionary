# SCIM 2.0 User Provisioning, Group Sync, Deprovisioning

## Overview

The System for Cross-domain Identity and Management (SCIM) is an open standard for identity and access management (IAM) that enables the exchange of user identity information between different applications, services, and systems. SCIM 2.0 is the latest version of the SCIM standard, which offers enhanced features and improvements over the previous version.

## User Provisioning

SCIM 2.0 enables organizations to provision and deprovision users across multiple applications and services in a single, automated process. This includes:

*   **User creation**: Create new users with the required attributes, such as username, email, phone number, etc.
*   **User modification**: Update existing user attributes, such as password, department, manager, etc.
*   **User deletion**: Remove or deprovision users from the system.

## Group Sync

SCIM 2.0 allows for group membership synchronization between applications and services. This includes:

*   **Group creation**: Create new groups with the required attributes, such as name, description, etc.
*   **Group modification**: Update existing group attributes, such as group name, description, etc.
*   **Group deletion**: Remove or deprovision groups from the system.

## Deprovisioning

Deprovisioning is the process of removing a user or group from the SCIM system. This includes:

*   **Soft deprovisioning**: Mark a user or group as inactive, but preserve the historical data for auditing and compliance purposes.
*   **Hard deprovisioning**: Permanently remove a user or group from the system.

### Example Use Cases

*   **Automating user provisioning**: Create a workflow to automatically provision new users when they are created in the HR system.
*   **Automating group sync**: Create a workflow to automatically synchronize group membership between the application and the directory service.
*   **Deprovisioning users**: Create a workflow to automatically deprovision users when they leave the company or no longer have access.

### API Calls

The SCIM 2.0 API allows for the following calls:

*   **POST /Users**: Create a new user
*   **GET /Users**: Retrieve a user by ID
*   **PUT /Users/{id}**: Update an existing user
*   **DELETE /Users/{id}**: Delete a user
*   **GET /Groups**: Retrieve a list of groups
*   **POST /Groups**: Create a new group
*   **GET /Groups/{id}**: Retrieve a group by ID
*   **PUT /Groups/{id}**: Update an existing group
*   **DELETE /Groups/{id}**: Delete a group

### Benefits

SCIM 2.0 offers several benefits, including:

*   **Simplified user management**: SCIM 2.0 automates user provisioning, group sync, and deprovisioning, reducing manual errors and improving efficiency.
*   **Improved compliance**: SCIM 2.0 provides a clear audit trail and historical data, making it easier to ensure compliance with regulatory requirements.
*   **Better scalability**: SCIM 2.0 enables seamless integration with multiple applications and services, making it easier to scale and manage large user populations.
