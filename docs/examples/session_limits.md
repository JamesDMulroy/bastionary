import session_limits

# Set limits for multiple sessions
sessions = [
    session_limits.Session(1000, 1000),  # 1000 units, 1000 sessions
    session_limits.Session(500, 2000)  # 500 units, 2000 sessions
]

# Get the limits for each session
for session in sessions:
    session.get_limits()

# Get the overall session limit of the last created session
print(sessions[-1].get_overall_limit())
