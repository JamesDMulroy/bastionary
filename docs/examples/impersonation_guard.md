from impersonation_guard import ImpersonationGuard
from impersonation_guard.authenticators import Authenticator

# Create an instance of the guard with a key and authenticator
guard = ImpersonationGuard("my_secret_key", Authenticator("db_connection_string"))

# Use the guard to impersonate the user
guard.impersonate_user("username")

# The guard will raise an exception if the user is not authenticated
try:
    # Try to access a restricted resource
    restricted_resource = get_restricted_resource()
except Exception as e:
    print(e)
