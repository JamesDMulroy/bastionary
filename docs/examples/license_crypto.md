from license_crypto import LicenseCrypto

# Define a custom LicenseCrypto object with a specific license type and name
lic = LicenseCrypto(
    license_type="Apache-2.0",
    license_name="Apache License 2.0"
)

# Print the license information
print(lic.license_type)  # Output: Apache-2.0
print(lic.license_name)  # Output: Apache License 2.0

# Get the license text
print(lic.license_text)  # Output: The Apache License, Version 2.0

# Check if the license is compatible with a specific license name
is_compatible = lic.is_compatible("MIT License")
print(is_compatible)  # Output: True
