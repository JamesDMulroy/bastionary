from pydantic import BaseModel, BaseConfig

class ConfigSchema(BaseConfig):
    json_encoders = {
        'datetime': lambda x: x.isoformat()
    }

class BaseRequestSchema(BaseModel):
    id: str
    name: str

class RequestSchema(BaseRequestSchema):
    description: str
    user_id: str

class BaseResponseSchema(BaseModel):
    success: bool

class ResponseSchema(BaseResponseSchema):
    message: str
    user: RequestSchema
