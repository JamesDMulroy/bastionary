# Bastionary API Surface

This is the top-level index of the API surface of Bastionary. It's divided into domains, with each domain containing the major endpoints.

## Configuration

* [Authentication](#authentication) - User authentication and authorization.
* [Authorization](#authorization) - Role-based access control and authorization.
* [Configuration](#configuration) - API configuration endpoints.

## Data Management

* [Data Management](#data-management) - Data creation, retrieval, and manipulation.
* [Data Types](#data-types) - Available data types.
* [Data Validation](#data-validation) - Data validation rules.

## Feature Management

* [Feature Management](#feature-management) - Feature creation, retrieval, and deletion.
* [Features](#features) - Available features.
* [Feature Flags](#feature-flags) - Feature flag management.

## User Interface

* [User Interface](#user-interface) - User interaction and feedback.
* [Notifications](#notifications) - Notifications and events.

## Other

* [About](#about) - General information and meta data.
* [Errors](#errors) - Error handling and debugging information.

## Auth

* **POST** `/auth/login` - Login endpoint.
* **POST** `/auth/logout` - Logout endpoint.

## Configuration

* **GET** `/api/auth/config` - Get configuration.
* **PATCH** `/api/auth/config` - Update configuration. (Only accessible with `admin` role)

## Authorization

* **POST** `/api/auth/rbac/roles` - Create a new role. 
* **POST** `/api/auth/rbac/users` - Create a new user. 
* **GET** `/api/auth/rbac/permissions` - Get all permissions. 
* **GET** `/api/auth/rbac/users/{userId}/roles` - Get all roles for a user. 

## Data Management

* **POST** `/api/data` - Create a new data object.
* **GET** `/api/data/{id}` - Get a single data object.
* **DELETE** `/api/data/{id}` - Delete a data object.
* **PUT** `/api/data/{id}` - Update a data object.

## Data Types

* **GET** `/api/types` - Get all data types.
* **POST** `/api/types` - Create a new data type. 

## Data Validation

* **POST** `/api/validate` - Validate a single data object.
* **POST** `/api/validate/batch` - Validate multiple data objects.

## Feature Management

* **POST** `/api/feature` - Create a new feature.
* **GET** `/api/feature/{id}` - Get a single feature.
* **DELETE** `/api/feature/{id}` - Delete a feature.
* **PUT** `/api/feature/{id}` - Update a feature.

## Features

* **GET** `/api/features` - Get all features.
* **GET** `/api/features/active` - Get all active features.

## Feature Flags

* **POST** `/api/feature-flags` - Create a new feature flag.
* **GET** `/api/feature-flags/{id}` - Get a single feature flag.
* **DELETE** `/api/feature-flags/{id}` - Delete a feature flag.
* **PUT** `/api/feature-flags/{id}` - Update a feature flag.

## User Interface

* **GET** `/api/ui/config/CLAUDE.md` - Get UI configuration from CLAUDE.md.
* **GET** `/api/ui/config/FEATURES.md` - Get UI configuration from FEATURES.md.
* **GET** `/api/ui/config/README.md` - Get UI configuration from README.md.
* **GET** `/api/ui/feedback` - Get user feedback. 
* **POST** `/api/ui/notifications` - Send a notification to the user. 

## Other

* **GET** `/api/about` - Get general information.
* **GET** `/api/errors` - Get last errors. 
* **GET** `/api/docs/CLAUDE.md` - Get CLAUDE.md file.
* **GET** `/api/docs/FEATURES.md` - Get FEATURES.md file.
* **GET** `/api/docs/README.md` - Get README.md file.
