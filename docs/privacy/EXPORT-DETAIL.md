**EXPORT-DETAIL**
================

**Export Data Details**

The Export Detail endpoint returns a detailed view of the export process, including a breakdown of the data included in the export and information about the export format.

### Response

The response to the `/export/EXPORT-DETAIL` endpoint is a JSON object with the following structure:

```json
{
  "export_id": "string",
  "format": "string",
  "type": "string",
  "start_date": "string",
  "end_date": "string",
  "total_records": "integer",
  "data": {
    "records": [
      "record": {
        "id": "string",
        "type": "string",
        "value": "string"
      }
    ]
  }
}

### Details

* `export_id`: A unique identifier for the export process.
* `format`: The format of the exported data (e.g. "json" or "zip").
* `type`: The type of data being exported (e.g. "data" or "metadata").
* `start_date` and `end_date`: The date range of the data being exported.
* `total_records`: The total number of records in the export.
* `data`: An array of records included in the export.
