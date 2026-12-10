from session_geographic import SessionGeographic
from session_geographic import get_distance

# Create a session
session = SessionGeographic("https://example.com/api")

# Set location and zoom level
session.set_location("New York", 12)

# Get the session's location
print(session.get_location())

# Get the distance between two locations
print(get_distance(session, "Paris", 11))

# Update the session's location
session.update_location("Tokyo", 15)

# Get the session's location
print(session.get_location())
