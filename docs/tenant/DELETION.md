# Deletion Process

**Soft-Delete**

When you soft-delete an object, the object is marked as deleted in the database but is not removed. This allows for recovery if needed. The soft-delete process is reversible and will not result in data loss.

### Steps

1. Mark the object as deleted with the `is_deleted` flag set to true.

### Example

```sql
UPDATE objects
SET is_deleted = true
WHERE id = <object_id>;

### Audit

The soft-delete action will be logged in the audit log.

**Data Export**

When a soft-delete occurs, the object's data will not be included in exports.

### Soft-Delete Log

The soft-delete action will be logged with the following information:

* Object ID
* User ID
* Deletion timestamp

**Hard-Delete**

When you hard-delete an object, the object is permanently removed from the database. This process is irreversible and will result in data loss.

### Steps

1. Remove the object from the database using the following SQL command:

```sql
DELETE FROM objects
WHERE id = <object_id>;

### Audit

The hard-delete action will be logged in the audit log.

**Audit Log**

The hard-delete action will be logged with the following information:

* Object ID
* User ID
* Deletion timestamp

**Note**

Hard-delete should only be used in exceptional circumstances where data loss is acceptable.
