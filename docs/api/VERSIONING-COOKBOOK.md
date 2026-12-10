# Versioning CookBook

## Pattern: Adding fields

You can add a new field to a class using the following pattern:

# Add Field Pattern

## Step 1: Define the new field

Define the new field with its name and type in the `__annotations__` field.

## Step 2: Add the field to the `fields` list

Add the new field to the `fields` list in the `__annotations__` field.

## Example

```python
from typing: Dict[str, Any] = {"name": {"type": "string"}}

# Adding field
annotations["new_field"] = {"type": "integer"}
fields["new_field"] = "example"

## Pattern: Removing fields

You can remove a field using the following pattern:

### Step 1: Remove the field from the `fields` list

Remove the field from the `fields` list in the `__annotations__` field.

## Step 2: Remove the field from the `type` dictionary

Remove the field from the `type` dictionary in the `__annotations__` field.

## Example

```python
# Removing field
del annotations["new_field"]
del fields["new_field"]

## Pattern: Renaming fields

You can rename a field using the following pattern:

### Step 1: Define the new name in the `fields` list

Define the new name for the field in the `fields` list in the `__annotations__` field.

### Step 2: Update the field's type in the `type` dictionary

Update the field's type in the `type` dictionary in the `__annotations__` field.

## Example

```python
# Renaming field
fields["new_name"] = "new_field"
annotations["new_name"]["type"] = "string"

## Pattern: Type changes

You can change the type of a field using the following pattern:

### Step 1: Update the field's type in the `type` dictionary

Update the field's type in the `type` dictionary in the `__annotations__` field.

## Step 2: Update the field's value

Update the field's value in the `fields` list in the `__annotations__` field.

## Example

```python
# Changing type
annotations["existing_field"]["type"] = "integer"
fields["existing_field"] = 1

## Pattern: Adding new types

You can add a new type using the following pattern:

### Step 1: Add the new type to the `types` list

Add the new type to the `types` list.

### Step 2: Update the `type` dictionary

Update the `type` dictionary in the `__annotations__` field.

## Example

```python
# Adding new type
types = ["string", "integer", "boolean"]
annotations["new_type"] = {"type": "new_type"}

## Pattern: Removing types

You can remove a type using the following pattern:

### Step 1: Remove the type from the `types` list

Remove the type from the `types` list.

### Step 2: Remove the type from the `type` dictionary

Remove the type from the `type` dictionary in the `__annotations__` field.

## Example

```python
# Removing type
types.remove("removed_type")
del annotations["removed_type"]
