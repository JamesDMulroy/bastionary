# Importing the necessary library
from pydantic import BaseModel

# Defining the schema classes
class RiskRequest(BaseModel):
    class Config:
        anystr = AnyStr

    engine: str
    model_version: str
    risk_score: float
    risk_type: str

class RiskResponse(BaseModel):
    class Config:
        anystr = AnyStr

    engine: str
    model_version: str
    risk_score: float
    risk_type: str

class RiskConfig(BaseModel):
    class Config:
        anystr = AnyStr

    engine: str
    model_version: str
    model_id: str

# Defining the schema classes
class Model(BaseModel):
    class Config:
        anystr = AnyStr

    id: str
    name: str
    version: str
