from pydantic import BaseModel
from typing import List, Dict

class PolicyBase(BaseModel):
    id: str
    name: str
    enabled: bool

class PolicyConfig(BaseModel):
    name: str
    type: str
    description: str
    config: Dict[str, str]

class Rule(BaseModel):
    id: str
    policy_id: str
    name: str
    enabled: bool
    config: Dict[str, str]

class PolicyConfigSchema(BaseModel):
    policies: List[PolicyBase]
    rules: List[Rule]

class PolicyRequest(BaseModel):
    policy_id: str
    rules: List[Rule]

class RuleRequest(BaseModel):
    policy_id: str
    name: str
    enabled: bool

class PolicyResponse(BaseModel):
    policy: PolicyBase

class RuleResponse(BaseModel):
    rule: Rule

class PolicyListResponse(BaseModel):
    policies: List[PolicyBase]
