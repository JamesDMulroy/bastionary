**EXPORT-REGION.md**
================

## Export Region

### Overview

The `EXPORT-REGION` command exports the region from the database to a file in the current working directory.

### Usage

The `EXPORT-REGION` command takes the following arguments:

* `--region-name`: The name of the region to export.
* `--file-name`: The name of the file to export to (default: "export.json").
* `--encryption-at-rest` : Whether or not to include encryption at rest.

### Example

To export the region to a file named "region.json" with encryption at rest, you can use the following command:

```bash
EXPORT-REGION --region-name="my_region" --file-name="region.json" --encryption-at-rest

### Available Options

* `--region-name`: The name of the region to export.
* `--file-name`: The name of the file to export to.
* `--encryption-at-rest`: Whether or not to include encryption at rest.
* `--audit-log`: Whether or not to include the audit log.
* `--constrained-to`: The job constrained to a specific home region.
