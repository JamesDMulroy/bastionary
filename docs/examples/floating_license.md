from bastion import floating_license

# Define a license key with custom validation function
def custom_validation(license_key):
    # Validate the license key using a custom method
    return license_key == "my_custom_key"

license_key = "my_secret_key"
if floating_license.check_license(license_key, custom_validation):
    print("License is valid with custom validation")
else:
    print("License is invalid with custom validation")
