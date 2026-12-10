import offline_license

# Define a dictionary with your license information
license_info = {
    "name": "My Offline License",
    "description": "This is a test license"
}

# Create a new offline license token
token = offline_license.create_token(license_info)

# Verify the token
if offline_license.verify_token(token):
    print("License is valid")
else:
    print("License is invalid")
