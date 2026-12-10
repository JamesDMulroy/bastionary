Bastionary
================

Export Formats
------------

Bastionary exports data in three formats:

### CSV

*   **Header-based:** Exporting as a CSV with a header row for each data point. 
    *   Example: `bastionary export data.csv`
*   **No Header:** Exporting as a CSV with no header row, suitable for importing into most tools.
    *   Example: `bastionary export noheader.csv`

### JSON

*   **Header-based:** Exporting as a JSON with a header row for each data point. 
    *   Example: `bastionary export data.json`
*   **No Header:** Exporting as a JSON with no header row, suitable for importing into most tools.
    *   Example: `bastionary export noheader.json`

### XML

*   **Header-based:** Exporting as an XML file with a header row for each data point.
    *   Example: `bastionary export data.xml`
*   **No Header:** Exporting as an XML file with no header row, suitable for importing into most tools.
    *   Example: `bastionary export noheader.xml`

Import Sources
------------

Bastionary supports importing data from the following sources:

### CSV

*   **Header-based:** Importing from a CSV with a header row for each data point.
    *   Example: `bastionary import data.csv`
*   **No Header:** Importing from a CSV with no header row.
    *   Example: `bastionary import noheader.csv`

### JSON

*   **Header-based:** Importing from a JSON file with a header row for each data point.
    *   Example: `bastionary import data.json`
*   **No Header:** Importing from a JSON file with no header row.
    *   Example: `bastionary import noheader.json`

### XML

*   **Header-based:** Importing from an XML file with a header row for each data point.
    *   Example: `bastionary import data.xml`
*   **No Header:** Importing from an XML file with no header row.
    *   Example: `bastionary import noheader.xml`

Migration Tooling
----------------

Bastionary provides a built-in migration tool for converting between formats.

### CSV to JSON

*   `bastionary migrate csv data.csv`
*   `bastionary migrate csv data.json`

### JSON to CSV

*   `bastionary migrate json data.json`
*   `bastionary migrate json data.csv`

### XML to CSV

*   `bastionary migrate xml data.xml`
*   `bastionary migrate xml data.csv`

Integrity Verification
-------------------

Bastionary provides an option to verify the integrity of the exported data.

*   `bastionary verify export data.csv`
*   `bastionary verify export data.json`
*   `bastionary verify export data.xml`

Note: The actual commands may vary depending on the environment and configuration.
