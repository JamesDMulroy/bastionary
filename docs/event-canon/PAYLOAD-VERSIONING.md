`### PAYLOAD VERSIONING
#### Schema Version
In order to support versioning of payloads in the app, we need to define a schema version field in the payload.

#### Breaking Change Rule
When introducing a breaking change to the payload schema, the following rules should be followed:

*   A new version of the payload must be created with a new schema version number.
*   The new schema version number should be greater than the previous version number.
*   All existing payloads with the previous schema version should be supported for a certain period of time after the breaking change is introduced.
*   The new payload version should be able to be used in parallel with the old version.

#### Parallel Version Support
The app should be able to support multiple versions of the payload in parallel for a certain period of time. This allows for a gradual transition from the old version to the new version.

#### Implementation
To support payload versioning, we will use the following approaches:

*   Use a version field in the payload that indicates the version of the schema used to create the payload.
*   Store all payloads in a versioned repository or database.
*   When querying for payloads, the app should use the version field to determine which version of the payload to return.
*   The app should be able to handle payloads with different versions in parallel.

#### Example
For example, if we introduce a breaking change to the payload schema, we can create a new version of the payload with a new schema version number. The old version of the payload can still be used for a certain period of time before it is deprecated.

```json
{
  "schema_version": 1,
  "data": "some data"
}

```json
{
  "schema_version": 2,
  "data": "some new data"
}

The app should be able to return both versions of the payload in parallel until all payloads with the old version are deprecated.

#### Versioning Strategies
We can use different versioning strategies, such as:

*   **Semantic Versioning**: This strategy involves using a major version number followed by a minor version number and a patch number (e.g., `1.0.0`).
*   **Date Versioning**: This strategy involves using a timestamp or date in the version field (e.g., `2023-03-01`).
*   **UUID Versioning**: This strategy involves using a unique identifier for each version (e.g., `1e2f3a4b5c6d7e8f9g`).
