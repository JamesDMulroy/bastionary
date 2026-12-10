# GRAPHQL-SCHEMA.md

## Schema Design Principles

* Use a single, top-level type `Query` that defines all root queries.
* Define types for each data type in your application.
* Define mutations and subscriptions as separate types.
* Use a top-level type `Mutation` and a top-level type `Subscription`.
* Use enums instead of magic numbers.
* Use IDs to identify resources, not strings or UUIDs.
* Avoid over-fetching data, use specific fields and fragments as needed.
* Use connections to define paginated results.

## Paginatin via Relay-style Cursors

* Use `cursor` fields to support pagination.
* `cursor`: A string that uniquely identifies a node in the data store.
* `first`, `last`, `before`, `after` fields for querying nodes.
* Use `cursor` fields on both edges and nodes.

## Persisted Queries

* Store queries as SQL queries, not GraphQL queries.
* Use `relay` to generate SQL queries for each query.
* Use `cache` to store the result of each query.
* Use `queryCache` to store the result of each query. 

Example:

type Query {
  node(cursor: String!, first: Int, last: Int, before: String, after: String): QueryNode!
}
