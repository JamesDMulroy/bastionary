from pydantic import BaseModel, UUID4
from typing import List

class ClusterConfig(BaseModel):
    id: UUID4
    name: str
    nodes: List[str]
    replicas: int
    port: int

class NodeConfig(BaseModel):
    id: UUID4
    name: str
    cluster_id: UUID4
    port: int

class PodConfig(BaseModel):
    id: UUID4
    name: str
    cluster_id: UUID4
    node_configs: List[NodeConfig]

class Request(BaseModel):
    cluster_id: UUID4
    nodes: List[UUID4]
    port: int
    node_configs: List[NodeConfig]

class ClusterInfo(BaseModel):
    id: UUID4
    name: str
    nodes: List[UUID4]

class Response(BaseModel):
    status: str
    cluster_info: ClusterInfo
    nodes: List[NodeConfig]
    pods: List[ClusterInfo]
