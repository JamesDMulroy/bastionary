**Cursor-Based Pagination**
=====================

### Overview

This pattern uses a cursor to retrieve pages of data, typically from a database. The cursor is a random-access pointer that allows the client to request the next or previous page of results.

### Server-Sent Events (SSE)

To use cursor-based pagination with Server-Sent Events, the server will send events to the client as new results become available. Here's an example of how this might look in code:

```http
// GET /api/COOKBOOK-PAGINATION/cursor

Accept: text/event-stream

// Response
data: {"cursor": "12345", "results": [...]}

### KeySet-Based Pagination

To use keyset-based pagination, the server will return a set of keys that represent the pages of data. The client can then use these keys to request the next or previous page. Here's an example of how this might look in code:

```http
// GET /api/COOKBOOK-PAGINATION/keyset

Accept: application/json

// Response
{"keyset": ["key1", "key2", "key3"]}

### Cursor/Offset-Based Pagination

To use cursor/offset-based pagination, the server will return a cursor that represents the last result returned, and the client will send this cursor back to the server with an offset to request the next page. Here's an example of how this might look in code:

```http
// GET /api/COOKBOOK-PAGINATION/cursor

Accept: application/json

// Response
{"cursor": "xyz", "results": [...]}

// Client sends back the cursor to request the next page
// GET /api/COOKBOOK-PAGINATION/cursor?cursor=xyz

Accept: application/json

// Response
{"cursor": "abc", "results": [...]}
