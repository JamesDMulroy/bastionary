from pydantic import BaseModel

class PasswordStrength(BaseModel):
    password: str
    min_length: int
    max_length: int
    has_digit: bool

class Response(BaseModel):
    result: str
    strength: int
    score: str

class Config(BaseModel):
    min_length: int
    max_length: int
    has_digit: bool

class Request(BaseModel):
    password: str
    config: Config
