**Bulk Update Endpoints**
=====================

### Overview

The following endpoints are used to perform bulk CRUD (Create, Read, Update, Delete) operations on a set of items.

### Bulk Create
------------

#### `POST /api/bastionary/bulk-create`

Create multiple items in a single request.

*   **Request Body:** An array of item objects, each with its own properties and values.
*   **Response:**
    +   **200 OK:** Array of created items.
    +   **400 Bad Request:** If any item in the request body is invalid or malformed.
*   **Example Request:**
    ```json
[
  {
    "id": 1,
    "name": "Item 1"
  },
  {
    "id": 2,
    "name": "Item 2"
  }
]
*   **Example Response:**
    ```json
[
  {
    "id": 1,
    "name": "Item 1"
  },
  {
    "id": 2,
    "name": "Item 2"
  }
]

### Bulk Update
------------

#### `POST /api/bastionary/bulk-update`

Update multiple items in a single request.

*   **Request Body:** An array of item objects, each with its own properties and values.
*   **Response:**
    +   **200 OK:** Array of updated items.
    +   **400 Bad Request:** If any item in the request body is invalid or malformed.
*   **Example Request:**
    ```json
[
  {
    "id": 1,
    "name": "New Item 1"
  },
  {
    "id": 2,
    "name": "New Item 2"
  }
]
*   **Example Response:**
    ```json
[
  {
    "id": 1,
    "name": "New Item 1"
  },
  {
    "id": 2,
    "name": "New Item 2"
  }
]

### Bulk Delete
------------

#### `POST /api/bastionary/bulk-delete`

Delete multiple items in a single request.

*   **Request Body:** An array of item ids.
*   **Response:**
    +   **200 OK:** Array of deleted item ids.
    +   **400 Bad Request:** If any item id is invalid or not found.
*   **Example Request:**
    ```json
[1, 2, 3]
*   **Example Response:**
    ```json
[1, 2, 3]

### Maximum Items
--------------

#### `GET /api/bastionary/limits`

Return the maximum number of items that can be sent in a single bulk update request.

*   **ResponsechartInstance:** Maximum number of items.

### Partial Failure Reporting
-------------------------

#### `POST /api/bastionary/bulk-report`

Report partial failures for a bulk update request.

*   **Request Body:** An array of item ids and their corresponding errors.
*   **Response:**
    +   **200 OK:** Array of reported failures.
    +   **400 Bad Request:** If any item id is invalid or not found.

### Example Request:
```json
[
  {
    "id": 1,
    "error": "Invalid item"
  },
  {
    "id": 2,
    "error": "Item not found"
  }
]
*   **Example Response:**
```json
[
  {
    "id": 1,
    "error": "Invalid item"
  },
  {
    "id": 2,
    "error": "Item not found"
  }
]
