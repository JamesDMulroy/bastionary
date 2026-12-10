from db_admin import connect, select

# Connect to a PostgreSQL database using SSL encryption
conn = connect(
    "localhost",
    database="my_database",
    user="my_user",
    password="my_password",
    host="localhost",
    port=5432,
    ssl=True
)

# Select all records from the 'users' table
records = select("SELECT * FROM users")

# Print the records
for record in records:
    print(record)

# Close the connection
conn.close()
