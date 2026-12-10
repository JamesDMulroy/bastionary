# Import the Bastionary module and its dependencies
from bastionary import User, Location

# Create a user with a location
user = User(name="Jane Doe", email="janedoe@example.com", location=Location(city="New York", country="USA"))

# Print the user's name, email and location
print(user.name)
print(user.email)
print(user.location.city)
print(user.location.country)

# Access nested attributes
print(user.location)
