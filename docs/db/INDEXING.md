# Indexing in Bastionary

## Types of Indexes
### Primary Indexes

* Primary indexes are used to speed up data retrieval for a specific table or column.
* They are created on a single column.
* Example:
```sql
CREATE INDEX index_name ON table_name (column_name);
### Secondary Indexes

* Secondary indexes are used to speed up data retrieval for a specific table or query.
* They are created on multiple columns.
* Example:
```sql
CREATE INDEX index_name ON table_name (column1, column2);
### Composite Indexes

* Composite indexes are used to speed up data retrieval for multiple tables.
* They are created on multiple columns from multiple tables.
* Example:
```sql
CREATE INDEX index_name ON table1 (column1, column2), table2 (column3, column4);
### Partial Indexes

* Partial indexes are used to speed up data retrieval for a specific portion of a table.
* They are created on a specific subset of columns.
* Example:
```sql
CREATE INDEX index_name ON table_name (column1, column2, column3) WHERE column4 = 'value';
### When to Add Indexes

* Add an index when:
	+ You frequently query a specific table or column.
	+ You perform a query that uses a `WHERE` or `JOIN` clause on a specific column.
	+ You notice slow query performance.
* Remove an index when:
	+ The table is relatively small.
	+ The index is not frequently used.

## Monitoring Index Bloat

* Index bloat occurs when an index is not being used or maintained.
* Symptoms of index bloat:
	+ Index size is large and not being used.
	+ Index is not being updated or maintained.
* To monitor index bloat:
	+ Check the `pg_stat_user_indexes` view.
	+ Use the `ANALYZE INDEX` command.
	+ Use the `VACUUM` command to reclaim space.
