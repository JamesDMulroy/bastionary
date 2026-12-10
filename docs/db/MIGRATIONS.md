**Migration Tooling**

### Overview

Our migration tool is designed to handle database schema changes in a way that minimizes downtime and ensures data consistency. The goal of this document is to outline the best practices for naming, forward-only vs reversible migrations, and rollback safety.

### Naming Conventions

*   **Prefixes:**
    *   `m` for migrations that add new functionality (e.g., `m001_add_new_column.sql`)
    *   `d` for migrations that remove functionality (e.g., `d001_remove_old_column.sql`)
    *   `t` for migrations that change existing functionality (e.g., `t001_update_column_type.sql`)
*   **Description:** A brief description of the migration, including:
    *   The purpose of the migration
    *   Any relevant details about the changes being made
*   **Versioning:** Migrations should have a unique version number (e.g., `m001_`, `d002_`, `t003_`)

### Forward-Only vs Reversible

*   **Forward-only:** Migrations that can only be applied once, e.g., `m001_add_new_column.sql`.
*   **Reversible:** Migrations that can be applied in either direction, e.g., `t001_update_column_type.sql`. These migrations should be designed to revert changes made in the previous step.

### Zero-Downtime Patterns

*   **Use of triggers:** To avoid locking the entire database, use triggers to implement migration logic.
*   **Use of temporary tables or views:** Create temporary tables or views to store data during the migration process.
*   **Use of replication:** Replicate the data before making changes to the schema.

### Rollback Safety

*   **Use of checksums:** Store a checksum of the original data before making changes.
*   **Use of versioning:** Keep track of the version of each migration applied to the database.
*   **Use of scripts:** Create scripts to roll back changes in case of errors.

### Example Migration

Here's an example of a migration that updates a column type:

```sql
-- m003_update_column_type.sql

-- Description: Update the column type of the "user" table from text to varchar(255)

-- Create a temporary table to store the data
CREATE TABLE temp_user (
    id INT PRIMARY KEY,
    name VARCHAR(255)
);

-- Get the data from the original table
INSERT INTO temp_user (id, name)
SELECT id, name
FROM user;

-- Drop the original table
DROP TABLE user;

-- Create the new table with the updated column type
CREATE TABLE user (
    id INT PRIMARY KEY,
    name VARCHAR(255)
);

-- Insert the data into the new table
INSERT INTO user (id, name)
SELECT id, name
FROM temp_user;

-- Drop the temporary table
DROP TABLE temp_user;
