from session_service import session

# Create a new session with custom metadata
custom_session = session.create_session({
    "username": "john.doe",
    "client_ip": "192.168.1.1",
    "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win10; en-US) AppleWebKit/537.36 (KHTML, Gecko) Chrome/77.0.3905.25 Safari/537.36"
})

# Get session metadata
print(custom_session.get_metadata())

# Update session metadata
custom_session.update_metadata({
    "username": "jane.doe"
})

# Delete session
custom_session.delete()
