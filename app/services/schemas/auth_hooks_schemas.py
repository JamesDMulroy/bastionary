# Base request model

from pydantic import BaseModel

class AuthRequest(BaseModel):
    user_id: int
    token: str
    method: str
    path: str
    body: Union[Dict, List[Dict]]

# Base response model

from pydantic import BaseModel

class AuthResponse(BaseModel):
    status: int
    message: str
    user: Dict
    error: Dict

# Base config model

from pydantic import BaseModel

class AuthConfig(BaseModel):
    secret_key: str
    token_expiration: int
    allowed_methods: List[str]
    allowed_paths: List[str]

# Additional models

class TokenRequest(AuthRequest):
    user: str
    expires: int

class TokenResponse(AuthResponse):
    token: str

class UserRequest(AuthRequest):
    email: str
    password: str

class UserResponse(AuthResponse):
    user_id: int
    username: str
    email: str
    token: str
