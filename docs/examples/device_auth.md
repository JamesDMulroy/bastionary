# Import the required modules
from bastionary.device_auth import DeviceAuth

# Define a custom permission function to check if a user can access a specific resource
def can_access_resource(user, resource):
    return user.permissions & resource.permission_mask

# Create a new user with an existing device ID
user = DeviceAuth.create_user('device_id', 'username')

# Create a new resource with a specific permission mask
resource = Resource('resource_name', 0x10)  # 0x10 means only admin can access

# Authenticate the user and check if they can access the resource
if user.authenticate() and can_access_resource(user, resource):
    print("User has access to the resource!")
