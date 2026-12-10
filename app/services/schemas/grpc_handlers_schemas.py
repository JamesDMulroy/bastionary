from pydantic import BaseModel
from pydantic import validator

class RequestSchema(BaseModel):
    method: str
    path: str
    headers: dict
    query: dict
    params: dict
    body: dict

class ResponseSchema(BaseModel):
    status_code: int
    body: dict

class ConfigSchema(BaseModel):
    port: int
    host: str
    secret: str

class GRPCRequestSchema(RequestSchema):
    class Config:
        alias_system: str = "grpc"

    class ConfigValidator(validator.Validator):
        def validate_alias_system(value: str) -> None:
            if value != Config.alias_system:
                raise ValueError("Expected 'grpc' but got '{}'".format(value))

class GRPCResponseSchema(ResponseSchema):
    class Config:
        alias_system: str = "grpc"

    class ConfigValidator(validator.Validator):
        def validate_alias_system(value: str) -> None:
            if value != Config.alias_system:
                raise ValueError("Expected 'grpc' but got '{}'".format(value))
