**STORAGE RULES**

### Encryption at Rest

- All data stored in production environments will be encrypted.
- Encryption keys will be stored in AWS Key Management Service (KMS).
- Rotation of keys will be done according to the following schedule:
    - Monthly rotation for keys used for data in use.
    - Quarterly rotation for keys used for data not in use.

### Separate Database Per Region

- Each region will have its own database instance.
- Databases will be named after the region they are in (e.g. `us-east-1`).
- Databases will be separated into categories based on their purpose (e.g. `users`, `logs`, `config`).

### Retention by Category

- Data will be retained for the following periods based on category:
    - User data: 1 year.
    - Log data: 30 days.
    - Configประก data: 1 day.
- Data will be archived after the retention period.
- Archiving will be done according to the following schedule:
    - Daily at midnight.
    - Archived data will be stored in a separate instance for each region.
- Data will be purged after 1 year.
