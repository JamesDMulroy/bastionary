**Migration Tooling**
================

Overview
--------

The migration tooling for the app Bastionary provides a set of scripts and utilities to manage schema migrations.

**Migration Scripts**
----------------

### Migrate Up

The `migrate_up` script is used to migrate the database schema up to the latest version.

```bash
# Migrate the database schema up
npx run migrate-up

### Migrate Down

The `migrate_down` script is used to migrate the database schema down to a specified version.

```bash
# Migrate the database schema down to version 1
npx run migrate-down 1

### Print Current Version

The `print_current_version` script prints the current database schema version.

```bash
# Print the current database schema version
npx run print-current-version

### Check Version

The `check_version` script checks if the current database schema version matches the expected version.

```bash
# Check if the current database schema version matches version 1
npx run check-version 1

**Data Backfill**
----------------

The `data_backfill` script is used to backfill data into the database.

### Backfill Data

The `backfill_data` script is used to backfill data into the database for a specified entity.

```bash
# Backfill data into the database for entity 'users'
npx run backfill-data 'users'

### Backfill All Data

The `backfill_all_data` script is used to backfill all data into the database.

```bash
# Backfill all data into the database
npx run backfill-all-data

**Expand-Contract**
-----------------

The `expand_contract` script is used to expand or contract the database schema based on the provided options.

```bash
# Expand the database schema by adding a new table 'orders'
npx run expand-contract -t 'orders' --expand

# Contract the database schema by removing a table 'orders'
npx run expand-contract -t 'orders' --contract

Note: The `--expand` and `--contract` options can be combined to perform both expand and contract operations in one script call.

```bash
# Expand and contract the database schema by adding and removing a table 'orders'
npx run expand-contract -t 'orders' --expand --contract
