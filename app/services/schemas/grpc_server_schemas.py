from pydantic import BaseModel
from typing import Optional

class GRPCServerConfig(BaseModel):
    address: str
    port: int
    host: str
    cert_file: Optional[str]
    key_file: Optional[str]
    ca_cert_file: Optional[str]
    server_name: Optional[str]
    server_max_concurrent_requests: Optional[int]
    server_max_workers: Optional[int]
    grpc_max_concurrent_requests: Optional[int]
    grpc_max_workers: Optional[int]

class GRPCServerRequest(BaseModel):
    method: str
    path: str
    request: bytes
    metadata: Optional[dict]

class GRPCServerResponse(BaseModel):
    stream_id: int
    stream_name: str
    method: str
    path: str
    response: bytes
    end_stream: bool

class GRPCServerStatus(BaseModel):
    status: str
    message: str
    details: Optional[dict]
