# API Overview

## Overview of API Endpoints

The Bastionary API provides a set of endpoints for interacting with the system. Here is a high-level overview of the main endpoints:

### Authentication

*   All API endpoints require authentication. Authentication is done using a JSON Web Token (JWT) token, which is obtained by sending a POST request to the `/login` endpoint with a valid username and password.
*   The `Authorization` header is used to pass the JWT token for subsequent requests.

### Endpoints

#### User Management

*   `/users`: GET, POST, PUT, DELETE
	+ GET: Returns a list of all users
	+ POST: Creates a new user
	+ PUT: Updates an existing user
	+ DELETE: Deletes a user
*   `/users/{id}`: GET, PUT, DELETE
	+ GET: Returns a specific user by ID
	+ PUT: Updates an existing user
	+ DELETE: Deletes a user

#### Resource Management

*   `/resources`: GET, POST
	+ GET: Returns a list of all resources
	+ POST: Creates a new resource
*   `/resources/{id}`: GET, PUT, DELETE
	+ GET: Returns a specific resource by ID
	+ PUT: Updates an existing resource
	+ DELETE: Deletes a resource

#### Function Management

*   `/functions`: GET, POST
	+ GET: Returns a list of all functions
	+ POST: Creates a new function
*   `/functions/{id}`: GET, PUT, DELETE
	+ GET: Returns a specific function by ID
	+ PUT: Updates an existing function
	+ DELETE: Deletes a function

#### Clause Management

*   `/clauses`: GET, POST
	+ GET: Returns a list of all clauses
	+ POST: Creates a new clause
*   `/clauses/{id}`: GET, PUT, DELETE
	+ GET: Returns a specific clause by ID
	+ PUT: Updates an existing clause
	+ DELETE: Deletes a clause

## Request/Response Shapes

*   All requests and responses are in JSON format.
*   The response shapes are defined in the `schema/` directory.
*   The request shapes are defined in the `requests/` directory.

## Authentication and Authorization

*   Authentication and authorization are handled by the `AuthMiddleware` middleware.
*   The `FEATURES.md` file provides more information on authentication and authorization.

## Security

*   The `CLAUDE.md` file provides more information on security.
*   The `schema/` directory contains the security schema definitions.

## Functionality

*   The `FUNCTIONS.md` file provides more information on functionality.
*   The `schema/` directory contains the functionality schema definitions.

## Schema Definitions

*   The `schema/` directory contains the schema definitions for all data types.
*   The `schema/.petstore.xsd` file contains the XML schema definitions.

## Code Generation

*   The `schema/.petstore.yaml` file contains the OpenAPI definitions.
*   The `openapi/` directory contains the OpenAPI schema definitions.

## API Documentation

*   API documentation is generated using Swagger.
*   The `/docs/` directory contains the API documentation.

This overview provides a high-level view of the API endpoints, authentication requirements, and request/response shapes. Consult the `FEATURES.md`, `FUNCTIONS.md`, `CLAUDE.md`, and `schema/` directories for more information on specific features, functionality, and security.
