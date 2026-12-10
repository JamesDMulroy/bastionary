from typing import Any, Dict, List

BaseModel = type

from typing import BaseModel

from pydantic import BaseModel

class ReadReplicaRequest(BaseModel):
    query: str
    db_name: str

class ReadReplicaResult(BaseModel):
    result: str
    errors: List[str]
    meta: Dict[str, Any]

class ReadReplicasConfig(BaseModel):
    database: str
    replicas: List[str]

class ReadReplicasResult(BaseModel):
    results: List[ReadReplicaResult]
