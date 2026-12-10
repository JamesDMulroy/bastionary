# GraphQL Schema Design
## Overview

The GraphQL schema is the core of the Apollo Server application, defining how queries and mutations are implemented and interact with the data model.

## Persisted Queries

A persisted query is a query that is stored in the database, so when the same query is executed multiple times, the results can be served from the cache, rather than executing the query and then caching the results.

## Federation

Federation is a feature that enables multiple Apollo Server instances to share data between them. This allows for more complex, distributed data models that can be queried in a single GraphQL operation.

## Depth Limits

Depth limits control how far down the query can travel into the schema before an error is returned. This helps prevent a large, complex query from causing the server to run out of memory.
