from pydantic import BaseModel

class BaseSchema(BaseModel):
    class Config:
        orm_database: bool = False
        orm_max_recursive_depth: int = 3

class Credential(BaseModel):
    id: str
    username: str
    password: str
    secret_key: str
    user_type: str
    account_id: str
    account_name: str

class UserCredential(BaseModel):
    type: str
    user: Credential

class GroupCredential(BaseModel):
    type: str
    credentials: List[Credential]

class Credentials(BaseModel):
    users: List[UserCredential]
    groups: List[GroupCredential]
