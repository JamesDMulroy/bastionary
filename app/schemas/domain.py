from pydantic import BaseModel


class DomainVerifyParams(BaseModel):
    org_id: str
    domain: str


class DomainCreateParams(BaseModel):
    org_id: str
    domain: str
