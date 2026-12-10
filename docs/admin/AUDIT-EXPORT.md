# AUDIT-EXPORT

## Overview

The `admin-action audit export` endpoint allows users to export audit information from the admin panel.

## Endpoints

### Exporting audit information

- **`/admin/AUDIT-EXPORT`

## Parameters

| Parameter | Description |
| --- | --- |
| `format` | Format of the exported data (CSV, JSON, PDF) |
| `from` | Date range for exporting data. If left empty, data is exported up to current time. |
| `to` | Date range for exporting data. If left empty, data is exported up to current time. |

### Examples

```bash
# Export all audit information in CSV format
GET /admin/AUDIT-EXPORT?format=CSV

# Export audit information for 2021-01-01 to 2022-12-31 in JSON format
GET /admin/AUDIT-EXPORT?format=JSON&from=2021-01-01&to=2022-12-31

Note: The `from` and `to` dates are in the format `YYYY-MM-DD`. If left empty, the endpoint will return the latest available data.
