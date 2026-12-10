from pydantic import BaseModel

class Request(BaseModel):
    user_id: int
    username: str
    user_group: str
    timestamp: int
    query: str
    parameters: dict

class Response(BaseModel):
    user_id: int
    username: str
    user_group: str
    query: str
    parameters: dict

class Config(BaseModel):
    max_connections: int = 100
    db_name: str
    connection_limit: int
    db_user: str = "username"
    db_pass: str = "password"
    db_port: int = 5432
    db_host: str = "localhost"
    db_driver: str = "postgresql"
    db_path: str = "/path/to/db"
