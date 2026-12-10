from pydantic import BaseModel, BaseSettings

class EmailChangeRequest(BaseModel):
    email: str
    new_email: str
    change_password: bool = False

    class Config:
        validate = {
            'email': EmailValidator()
        }

class EmailValidator:
    def __get__(self, value: str) -> None:
        if not value:
            raise ValueError("Email is required")

    def __call__(self, value: str) -> None:
        if '@' not in value:
            raise ValueError("Invalid email format")

class EmailChangeResponse(BaseModel):
    email: str

class EmailChangeConfig(BaseSettings):
    class Config:
        anyOf = ['Request', 'Response']
        arbitrary_types_allowed = True
