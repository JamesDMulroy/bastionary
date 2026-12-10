# IMPORT-CSV

## Overview

`docs/io/IMPORT-CSV`

### Supported Columns

| Column Name        | Description          |
| ---              | ---                |
| `id`            | ID                |
| `type`          | Type               |
| `name`           | Name               |
| `description`     | Description         |
| `author`         | Author             |
| `date`           | Date               |
| `version`         | Version             |
| `url`            | URL                |

### Type Coercion

The following types are supported:

| Value    | Type          |
| ---     | ---            |
| `int`      | Integer         |
| `str`       | String          |
| `bool`      | Boolean          |
| `float`     | Floating Point    |
| `list`      | List            |
| `dict`      | Dictionary        |
| `tuple`     | Tuple            |

### Header Detection

The first row of the CSV file is assumed to be the header.

### Error Reporting

*   If the CSV file is not found, an `IOError` is raised.
*   If there are duplicate headers, an `ValueError` is raised.
*   If there are non-numeric or non-string values in a column, a `TypeError` is raised.

### Max-Row Policy

*   The maximum number of rows to import is 10,000. If more rows are present, an `IOError` is raised.

### Example

# IMPORT-CSV
## Supported Columns

| Column Name        | Description          |
| ---              | ---                |
| id              | ID                |
| type            | Type               |
| name            | Name               |
| description     | Description         |
| author          | Author             |
| date            | Date               |
| version         | Version             |
| url             | URL                |

```python
from io import IMPORT_Csv

# Load the csv file
csv_file = IMPORT_Csv("data.csv")

# Get the dataframe
data = csv_file.get_dataframe()

# Get the columns
columns = csv_file.get_columns()

# Print the columns
print(columns)

### Notes

*   This documentation is for the `docs/io/IMPORT-CSV` module.
*   For more information, refer to the [module documentation](https://example.com/docs/io/IMPORT-CSV).
*   This documentation is subject to change.
*   For any issues or corrections, please refer to the [issue tracker](https://example.com/issues/IMPORT-CSV).
