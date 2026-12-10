**Soft-Delete vs Hard-Delete**
==========================

### What's the difference?

*   **Soft-Delete**: When you soft-delete an object, it doesn't get immediately removed from the system. Instead, it gets marked as deleted, but the data is still stored in the database. This allows for more flexibility and recovery options.
*   **Hard-Delete**: When you hard-delete an object, it gets immediately and permanently removed from the system, and the data is no longer accessible.

### Soft-Delete

*   **Recovery Window**: After a soft-delete operation, the data is kept in a "recycle bin" for a specified period of time, usually a few days or weeks. During this time, you can recover the deleted data.
*   **Cascade Rules**: Soft-delete rules allow you to define rules for what happens to related objects when a parent object is soft-deleted. For example, you can set rules to either soft-delete or hard-delete related objects.

### Soft-Delete Example

*   When a user soft-deletes an object, it gets marked as deleted and moves to the recycle bin.
*   Related objects, like comments or ratings, are also marked as deleted and moved to the recycle bin.
*   After the recovery window has expired, the soft-deleted objects are permanently removed from the system.

### Recovery Example

*   When a user decides to recover a soft-deleted object, it is restored to its original state and moved back to the main data storage.
*   Related objects, like comments or ratings, are also restored and moved back to the main data storage.

### Hard-Delete

*   When a user hard-deletes an object, it is immediately and permanently removed from the system.
*   Related objects, like comments or ratings, are also hard-deleted and permanently removed from the system.
