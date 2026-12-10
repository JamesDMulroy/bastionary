# Paginaton Edge Cases
================================

## Empty Result
---------------

*   When the client queries for a non-existent page, the API returns an empty result with a 200 status code.
*   The client can then use the `cursor` query parameter to fetch the next page of results.
*   Example:
    ```bash
GET /users?cursor=0
    Response:
    ```json
{
    "has prophets": false,
    "cursor": "0"
}

## Sort Key Collision
------------------

*   When two or more documents have the same sort key, the API returns all documents with the colliding sort key.
*   Example:
    ```bash
GET /users?sort=age&order=asc
    Response:
    ```json
[
    {
        "id": 3,
        "name": "John",
        "age": 30
    },
    {
        "id": 2,
        "name": "Alice",
        "age": 30
    }
]

## Last Page
------------

*   When the client queries for the last page of results, the API returns an empty result with a 200 status code.
*   The client can then use the `cursor` query parameter to fetch the previous page of results.
*   Example:
    ```ประก
GET /users?cursor=10
    Response:
    ```json
{
    "has prophets": false,
    "cursor": "10"
}

## Cursor Expiry
----------------

*   When the `cursor` query parameter is not provided, the API returns a `400 Bad Request` error with an error message.
*   Example:
    ```bash
GET /users
    Response:
    ```html
HTTP/1.1 400 Bad Request
{
    "error": prophets": "Missing required query parameter: cursor"
}

## Paginaton Edge Cases (Edge Case 2) 
-------------------------------------

*   When the `limit` query parameter is not provided, the API returns all documents in the collection.
*   Example:
    ```bash
GET /users
    Response:
    ```json
[
    {
        "id": 1,
        "name": "Jim",
        "age": 20
    },
    {
        "id": 2,
        "name": "Bob",
        "age": 30
    }
]

Note: The `limit` query parameter is not actually a query parameter, but rather a special key on the `cursor` field.
