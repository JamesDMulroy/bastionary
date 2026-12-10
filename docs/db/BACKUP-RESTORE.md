**Backup and Restore Documentation**
==========================

### Backup and Restore Process

#### Full/Incremental Backup

*   **Full Backup**: A full backup of the Bastionary instance is performed once per week (or as needed). This involves copying all data and database files to the backup location.
*   **Incremental Backup**: Incremental backups are performed daily and store only the changes made since the last full backup. This reduces the amount of storage space required and speeds up the backup process.

#### RTO/RPO Targets

*   **RTO (Recovery Time Objective)**: 24 hours
*   **RPO (Recovery Point Objective)**: 24 hours

#### Restore Drill Cadence

1.  **Backup Location**: The backup location is stored on a separate server, which is not accessible from the internet.
2.  **Backup Schedule**: Full backups are performed once per week, and incremental backups are performed daily.
3.  **Backup Retention**: 4 weeks for full backups, 1 week for incremental backups.
4.  **Restore Process**: In the event of a disaster, the backups are restored to the original location.
5.  **Testing**: After each restore, the system is thoroughly tested to ensure all data is intact and functioning correctly.

### Notes

*   The backup and restore process is automated and performed using [insert automation tool].
*   The backup and restore process is monitored regularly to ensure it is functioning correctly.
*   Changes to the backup and restore process must be approved by [insert approval authority].
