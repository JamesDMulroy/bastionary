# protobuf-rules

This document outlines the rules and conventions for creating and modifying Protocol Buffer (protobuf) files used in the AppBastion API.

## Ownership

* All new protobuf files must be created in the `proto` directory.
* The ownership of existing protobuf files is shared among all contributors.
* Before modifying an existing protobuf file, please make sure to discuss and agree with all affected parties.

## Breaking-Change Rules

* Any breaking change must be accompanied by an entry in the [CHANGELOG.md](https://example.com/CHANGELOG.md) file.
* Any breaking change must be backwards compatible for at least 6 months.

## Schema Evolution

* The protobuf schema must evolve in sync with the API evolution.
* New fields and types must be backwards compatible with existing fields and types.
* Removed fields and types must be marked as deprecated for at least 6 months before removal.

### Examples

* When adding a new field, include a description of the field and the reasoning behind its addition.
* When removing a field, include a description of the field and a migration plan for affected clients.

### Guidelines

* Follow the [protobuf documentation](https://developers.google.com/protocol-buffers) for best practices.
* Use clear and consistent naming conventions for fields and messages.
* Avoid duplication of fields and messages.
