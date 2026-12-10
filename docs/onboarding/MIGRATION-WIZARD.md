# MIGRATION WIZARD

The migration wizard is a tool for importing data from competitor systems into Bastionary. It allows users to select which data elements to import, map them to Bastionary objects, and perform a partial import if necessary.

### Import Flow

The import flow consists of the following steps:

1. **Source Selection**: The user selects which competitor system they wish to import data from. Currently, the following sources are supported:
	* Competitor System A
	* Competitor System B
	* Competitor System C

2. **Data Selection**: The user selects which data elements they wish to import from the competitor system.
3. **Mapping**: The user maps the data elements from the competitor system to Bastionary objects.
4. **Partial Import**: If a partial import is selected, the user can choose which specific data elements to import.

### Mapping Rules

The following mapping rules are supported:

| Competitor System | Bastionary Object |
| --- | --- |
| Competitor System A | Bastionary Object A |
| Competitor System B | Bastionary Object B |
| Competitor System C | Bastionary Object C |

### Partial-Import Handling

If the user selects partial import, the following options are available:

* Import only the selected data elements
* Import all data elements except the selected ones

### Supported Sources

The following sources are supported:

* Competitor System A
* Competitor System B
* Competitor System C

### Partial Import Options

The following partial import options are available:

* Import only the selected data elements
* Import all data elements except the selected ones

### Artifact ID

The artifact ID is a unique identifier for each data element. It is used to map the data elements from the competitor system to Bastionary objects.

### Example

Here is an example of how to use the migration wizard:

1. Select Competitor System A as the source.
2. Select the data elements to import (e.g. Customer, Order, Product).
3. Map the data elements from Competitor System A to Bastionary objects (e.g. Customer -> Customer, Order -> Order, Product -> Product).
4. Select partial import and choose which data elements to import (e.g. only import Customer and Order).
