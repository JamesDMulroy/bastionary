# Pagination Cursor

The pagination cursor design is an opaque circle with a vertical line and an arrow pointing to the end of the cursor, indicating that there is more data to load.

## Sort Key Fields

The following fields are used to control the paginated data:

* `total`: the total number of items in the data set
* `start`: the starting index for the current page
* `end`: the ending index for the current page
* `current`: the current cursor index

## End Cursor Signal

To indicate that this is the last page, you can use the `endCursor` field. This field is an object with the following properties:

* `hasNextPage`: a boolean indicating that there is no more data to load
* `type`: the type of the cursor, in this case, "endCursor".

Example:
```json
{
  "endCursor": {
    "hasNextPage": false,
    "type": "endCursor"
  }
}

## Usage

To use this design, you would typically use it in a pagination component, such as a table or list, to indicate that there is more data to load.

Example:
```json
{
  "data": [
    // data...
  ],
  "hasMoreData": true,
  "endCursor": {
    "hasNextPage": false,
    "type": "endCursor"
  }
}

This design can be used in any situation where you need to indicate that there is more data to load, such as:

* Infinite scrolling
* Paginated lists or tables
* Infinite loading screens

The idea is to provide a clear and intuitive way to indicate that there is more data to load, without requiring the user to click on a "load more" button.
