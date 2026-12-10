from typing import Dict, List


class RequestSchema(BaseModel):
    id: str
    query: str
    variables: Dict[str, any]
    operationName: str
    extensions: Dict[str, Dict[str, any]]

class ResponseSchema(BaseModel):
    data: Dict[str, any]
    errors: List[Dict[str, any]]
    extensions: Dict[str, Dict[str, any]]

class QuerySchema(BaseModel):
    queryId: str
    request: RequestSchema
    response: ResponseSchema

class QueryOptionsSchema(BaseModel):
    schema: str
    query: str
    variables: Dict[str, any]

class SchemaSchema(BaseModel):
    query: str
    schema: QuerySchema

class ConfigSchema(BaseModel):
    api_key_header: str
    api_key: str
    url: str
    headers: Dict[str, str]
    query: QuerySchema
    schema: SchemaSchema
