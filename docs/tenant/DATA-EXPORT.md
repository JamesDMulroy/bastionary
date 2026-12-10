**Data Export Request**

**Overview**

You have requested the following data from the Bastionary database:

* Format: JSON, CSV, or ZIP
* Specific resource: `docs/tenant/DATA-EXPORT.md`
* Breakdown: per-resource
* GDPR compliance: Yes

**Export Details**

The requested data will be exported in the following formats:

### JSON
```json
{
  "resource": "docs/tenant/DATA-EXPORT.md",
  "format": "json",
  "data": {
    "title": "Bastionary Export",
    "description": "Data export from Bastionary database",
    "records": [
      {
        "id": 1,
        "name": "Tenant 1",
        "data": "some data"
      },
      {
        "id": 2,
        "name": "Tenant 2",
        "data": "some data"
      }
    ]
  }
}

### CSV
```csv
id,name,data
1,Tenant 1,some data
2,Tenant 2,some data

### ZIP
The data will be exported as a ZIP archive containing the following files:

* `tenant-1.json`: JSON representation of Tenant 1 data
* `tenant-2.json`: JSON representation of Tenant 2 data
* `tenant-data-export.md`: original `docs/tenant/DATA-EXPORT.md` file

**GDPR Compliance**

The exported data will be anonymized to comply with GDPR regulations. All personal identifiable information will be removed or pseudonymized to ensure that the data is not attributed to any individual.
