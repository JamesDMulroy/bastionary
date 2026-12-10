from bastion import login_history

# Create a new login history with custom settings
history = login_history.LoginHistory(
    log_format='%Y-%m-%d %H:%M:%S',  # Custom log format
    max_log_count=1000,  # Maximum log count
    max_log_size=10e6,  # Maximum log size
)

# Add multiple login events
history.add('user1', 'password1', '2022-01-01 12:00:00', 'success')
history.add('user2', 'password2', '2022-01-02 12:00:00', 'failure')

# Get the login history with custom log formatting
print(history.get_last_n_logins(5, log_format='%d/%m/%Y %H:%M:%S'))
