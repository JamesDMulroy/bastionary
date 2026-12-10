import geographic_session

# Initialize a geographic session with a custom timezone
session = geographic_session.Session(timezone="America/New_York")

# Create a new location and a new route
location = session.new_location("New York City", "USA")
route = session.new_route(location, "Boston", "USA")

# Get the route's distance and duration
distance, duration = route.get_distance_and_duration()

# Print the results
print(f"Distance: {distance} km")
print(f"Duration: {duration} minutes")
