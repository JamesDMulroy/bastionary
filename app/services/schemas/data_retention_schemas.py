from pydantic import BaseModel

class RequestSchema(BaseModel):
    class Config:
        extra = "allow"
    class Config:
        schema_extra = {
            "type": "object",
            "properties": {
                "start_time": {"type": "string"},
                "end_time": {"type": "string"},
                "data_type": {"type": "string"},
                "data": {"type": "string"}
            }
        }

class ResponseSchema(BaseModel):
    class Config:
        extra = "allow"
    class Config:
        schema_extra = {
            "type": "object",
            "properties": {
                "start_time": {"type": "string"},
                "end_time": {"type": "string"},
                "data_type": {"type": "string"},
                "data": {"type": "string"}
            }
        }

class ConfigSchema(BaseModel):
    class Config:
        extra = "allow"
    class Config:
        schema_extra = {
            "type": "object",
            "properties": {
                "start_time": {"type": "string"},
                "end_time": {"type": "string"},
                "data_type": {"type": "string"}
            }
        }
