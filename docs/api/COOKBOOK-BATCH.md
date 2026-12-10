**Cookbook Batch API**
======================

**Partial Failure Handling**
-------------------------

### Overview

In cases where the batch API fails to process some or all of the items in a batch, the batch API will return a response with an error.

### Response Structure

The batch API response will contain a collection of errors, where each error corresponds to the failure of a single item in the batch.

```json
{
  "errors": [
    {
      "item": "item_id_1",
      "error": {
        "code": "error_code_1",
        "message": "error_message_1"
      }
    },
    {
      "item": "item_id_2",
      "error": {
        "code": "error_code_2",
        "message": "error_message_2"
      }
    },
    ...
  ]
}

### Error Types

The following error types will be returned in the batch API response:

* **`item_not_found`**: The item is not found in the database.
* **`item_invalid`**: The item is invalid or malformed.
* **`item_not_allowed`**: The item is not allowed to be processed in the batch.
* **`item_processing_error`**: An error occurred while processing the item.
* **`item_delete_error`**: An error occurred while deleting the item.
* **`item_version_mismatch`**: The item version does not match the expected version.
* **`item_lock_error`**: An error occurred while locking the item.
* **`item_unlock_error`**: An error occurred while unlocking the item.

### Example

Here is an example of a batch API response with errors:

```json
{
  "errors": [
    {
      "item": "item_id_1",
      "error": {
        "code": "item_not_found",
        "message": "Item not found in database"
      }
    },
    {
      "item": "item_id_2",
      "error": {
        "code": "item_invalid",
        "message": "Item is invalid or malformed"
      }
    },
    {
      "item": "item_id_3",
      "error": {
        "code": "item_processing_error",
        "message": "Error occurred while processing item"
      }
    }
  ]
}

Note that this response structure is subject to change, and additional error types may be added in the future. Always consult the API documentation for the most up-to-date information.
