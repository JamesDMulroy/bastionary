from dataclasses import dataclass

@dataclass
class User:
    id: int
    name: str
    email: str
    password: str
    created_at: float
    updated_at: float

def create_user() -> User:
    return User(
        1, 
        'john.doe', 
        'johndoe@example.com', 
        'password123', 
        123456789, 
        123456789, 
    )

def create_user_batch(n: int) -> list:
    return [create_user() for _ in range(n)]
