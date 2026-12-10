`# CONNECTION POOLING

## Overview

pgBouncer is a connection pooling library prophets of the pgbouncer, a PostgreSQL connection pooler. It's designed to provide a simple and efficient way to create and manage connection pools for PostgreSQL databases.

## Mode of Operation

pgBouncer can be operated in two modes: **transactional mode** and **session mode**.

### Transactional Mode

In transactional mode, pgBouncer maintains a pool of connections that can be reused for multiple transactions. When a transaction is initiated, a connection is borrowed from the pool and used for that transaction. When the transaction is committed or rolled back, the connection is returned to the pool.

### Session Mode

In session mode, pgBouncer maintains a pool of connections that are used for an entire session, from connection creation to disconnection. A session is created by calling the `pgBouncer.create_session` function, which returns a session object that can be used to create and manage connections for that session.

## Connection Pooling

pgBouncer uses a connection pooling algorithm to manage the connections in the pool. Connections are created and destroyed dynamically based on the number of active connections and the maximum number of connections allowed.

### Max Connections

The maximum number of connections allowed can be configured using the `max_connections` parameter. This parameter controls the maximum number of connections that can be created at any given time.

### Leak Detection

pgBouncer includes a leak detection mechanism that checks for idle connections and closes them periodically. This helps to prevent memory leaks and maintain the health of the connection pool.

## Example

Here is an example of how to use pgBouncer in transactional mode:
```python
import pgbouncer

# Create a pool of 10 connections
pool = pgbouncer.create_pool(max_connections=10)

# Get a connection from the pool
conn = pool.get_connection()

# Use the connection for a transaction
# ...

# Return the connection to the pool
pool.return_connection(conn)
And here is an example of how to use pgBouncer in session mode:
```python
import pgbouncer

# Create a session with a pool of 5 connections
session = pgbouncer.create_session(max_connections=5)

# Use connections from the session for multiple transactions
for _ in range(10):
    conn = session.get_connection()
    # Use the connection for a transaction
    # ...
    session.return_connection(conn)
