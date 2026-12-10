# Database Failover and Restore from Backup

## Primary Failover

### Overview

A primary failover is a process of automatically switching to a secondary replica when the primary database becomes unavailable.

### Steps

1.  **Prepare for Failover**

    *   Ensure the secondary replica is ready to assume the role of the primary.
    *   Review the failover procedure and test it in a non-production environment.

2.  **Triggering Failover**

    *   The primary replica will automatically detect if it is no longer accessible.
    *   The failover process will be triggered, and the secondary replica will become the new primary.

## Replica Promotion

### Overview

Replica promotion is a process of promoting a secondary replica to become the new primary database.

### Steps

1.  **Prepare for Promotion**

    *   Ensure the replica is up to date with the latest changes.
    *   Review the promotion procedure and test it in a non-production environment.

2.  **Promote Replica**

    *   Execute the promotion command on the replica server.
    *   The replica will become the new primary database.

## Restore from Backup

### Overview

Restore from backup is a process of restoring the database from a previous backup.

### Steps

1.  **Backup Location**

    *   Identify the location of the backup.
    *   Ensure the backup is current and complete.

2.  **Restore**

    *   Execute the restore command on the database server.
    *   The database will be restored to a previous state.

### Customer Impact

#### Overview

The customer may experience a brief period of downtime during the failover or promotion process. The restore from backup process will restore the database to a previous state, but may also result in some loss of data.

#### Impact Analysis

*   **Failover**

    *   No data loss.
    *   Brief period of downtime.
    *   No impact on application or services.

*   **Replica Promotion**

    *   No data loss.
    *   Brief period of downtime.
    *   No impact on application or services.

*   **Restore from Backup**

    *   Potential data loss.
    *   Brief period of downtime.
    *   Potential impact on application or services.
