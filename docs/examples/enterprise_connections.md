from enterprise_connections import Connections

# Initialize connections with custom settings
conn_settings = {
    'host': 'localhost',
    'port': 27017,
    'timeout': 10
}

connections = Connections(conn_settings)

# Get connection to database 'mydb'
conn = connections.get_connection('mydb')

# Execute query on connection
conn.execute('my_collection.find()')
