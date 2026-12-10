# RESPONSE-SHAPE.md

## Overview

This document describes the structure of the response envelope for the Bastion API.

### Top-Level Envelope

The top-level envelope for the Bastion API response is a JSON object with the following structure:

```json
{
  "data": <response data>,
  "meta": <response metadata>,
  "links": <response links>,
  "errors": <response errors>
}

### Response Data

The `data` field contains the actual response data, which varies depending on the specific endpoint. For example:

* A user response would be a JSON object with `id`, `name`, and `email` properties.

### Response Metadata

The `meta` field contains additional metadata about the response, including:

* `timestamp`: The timestamp of the response.
* `revision`: The revision number of the response.

```json
{
  "meta": {
    "timestamp": "2022-01-01T12:00:00.000Z",
    "revision": 1
  }
}

### Response Links

The `links` field contains links to related resources, including:

* `self`: A link to the current resource.
* `prev`: A link to the previous resource.
* `next`: A link to the next resource.
* `first`: A link to the first resource.
* `last`: A link to the last resource.

```json
{
  "links": {
    "self": "https://api.example.com/users/1",
    "prev": "https://api.example.com/users/0",
    "next": "https://api.example.com/users/2",
    "first": "https://api.example.com/users/1",
    "last": "https://api.example.com/users/3"
  }
}

### Partial Response Patterns

The response can also include partial response patterns, which allow the client to retrieve only a subset of the response data. For example:

* `include`: A comma-separated list of fields to include in the response.
* `exclude`: A comma-separated list of fields to exclude from the response.

```json
{
  "data": {
    "include": ["id", "name"],
    "exclude": ["email"]
  }
}

### Errors

The `errors` field contains error messages and codes. For example:

```json
{
  "errors": [
    {
      "code": 404,
      "message": "Resource not found"
    }
  ]
}
