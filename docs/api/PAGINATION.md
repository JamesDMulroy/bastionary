`## API: Paginations

### Overview

This API is used for paginating a collection of data. It uses `cursor` and `offset` for pagination.
The response shape is the collection itself, without metadata.
`cursor` is a string that indicates the position of the last item in the collection.
`offset` is an integer that indicates the number of results to skip.
`maxResultWindow` is the maximum number of results to return.

#### Request

* `cursor`: string (optional)
* `offset`: integer (optional, default 0)
* `maxResultWindow`: integer (optional, default 20)

#### Response

* `items`: list of items

#### Example

* `GET /api/collection?cursor=last_item_123&offset=0&maxResultWindow=10`
* `GET /api/collection?cursor=last_item_123&offset=20&maxResultWindow=10`

### Errors

* `400 Bad Request`: Invalid `cursor` or `maxResultWindow`
* `404 Not Found`: No `cursor` or `maxResultWindow` provided`
* `500 Internal Server Error`: Internal server error`
