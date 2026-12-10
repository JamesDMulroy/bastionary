import gdpr.petitioner as gdpr

# Define a mock user data
user_data = {
    "name": "John Doe",
    "email": "john.doe@example.com"
}

# Create a new DSR
dsr = gdpr.DataSubjectRequest(user_data)

# Add a new field to the DSR
dsr.add_field("phone_number", "123-456-7890")

# Process the DSR
processed_data = gdpr.process_dsr(dsr)

# Print the processed data
print(processed_data)
