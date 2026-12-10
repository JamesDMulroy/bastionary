from dataclasses import dataclass

@dataclass
class UserMetadata:
    name: str
    email: str
    username: str
    profile_picture_url: str = None

def generate_test_user_metadata():
    name = 'John Doe'
    email = 'johndoe@example.com'
    username = 'johndoe'
    return UserMetadata(
        name = name,
        email = email,
        username = username,
        profile_picture_url = 'http://example.com/johndoe.jpg'
    )

def generate_test_user_metadata_invalid_data():
    name = 'John Doe'
    return UserMetadata(
        name = name,
        email = None,
        username = None
    )
