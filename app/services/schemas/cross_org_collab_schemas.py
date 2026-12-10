# cross_org_collab.py
import pydantic

class BaseRequest(pydantic.BaseModel):
    class Config:
        arbitrary_types_allowed = True

    id: str
    name: str

class Response(BaseRequest):
    class Config:
        arbitrary_types_allowed = True

    message: str

class UserRequest(BaseRequest):
    class Config:
        arbitrary_types_allowed = True

    id: str
    name: str

class Config(BaseRequest):
    class Config:
        arbitrary_types_allowed = True

    key: str
    value: str
