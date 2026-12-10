import consent

def test_consent_nested():
    # Create a nested dictionary with user attributes
    user_data = {
        "name": "Jane Doe",
        "contact": {
            "email": "jane@example.com",
            "phone": "123-456-7890"
        },
        "social_media": {
            "twitter": "jane_doe",
            "facebook": "jane_doe"
        }
    }

    # Create a Consent instance
    consent = consent.Consent(user_data)

    # Check consent for a specific attribute
    print(consent.check("name"))  # Output: True
    print(consent.check("email"))  # Output: True
    print(consent.check("phone"))  # Output: True
    print(consent.check("facebook"))  # Output: True
    print(consent.check("twitter"))  # Output: True
