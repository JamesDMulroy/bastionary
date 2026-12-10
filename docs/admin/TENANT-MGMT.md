# Tenant Management

## Overview

This document outlines the procedures and considerations for managing tenants in the Bastionary application.

### Scope

The following topics are covered in this document:

* Suspend/Resume Tenants
* Migrate Tenants
* Upgrade Plan
* Cancel Tenants
* Audit

## Suspend Tenants

When a tenant is suspended, the following actions occur:

* The tenant is no longer accessible to users.
* All API requests to the tenant are denied.
* The tenant's status is updated to "suspended".

### Migrate Tenants

When a tenant is migrated, the following actions occur:

* The tenant's data is moved to a new environment.
* The tenant's status is updated to "migrated".
* The old tenant is deleted.

### Upgrade Plan

When a tenant is upgraded, the following actions occur:

* The tenant's plan is updated to the new version.
* The tenant's status is updated to "upgraded".
* The upgrade process is triggered.

### Cancel Tenants

When a tenant is cancelled, the following actions occur:

* The tenant is deleted from the system.
* All associated data is removed.

### Audit

The following audit logs are maintained for tenant management:

* Suspend/Resume events
* Migrate events
* Upgrade Plan events
* Cancel events

Note: This is a Markdown document. Let me know if you'd like me to add any additional formatting or structure to this response.
