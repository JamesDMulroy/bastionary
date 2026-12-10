
from pydantic import BaseModel
from pydastic.schemas import Schema, BaseModel

class SAMLServiceSchema(Schema):
    class Config:
        schema_extra = 'saml_service'

class SAMLServiceRequestSchema(BaseModel):
    class Meta:
        title = 'SAML Service Request'

    service_name: str
    entity_id: str
    service_type: str
    request_id: str

class SAMLServiceResponseSchema(BaseModel):
    class Meta:
        title = 'SAML Service Response'

    service_name: str
    entity_id: str
    service_type: str
    response_id: str
    status: str
    message: str

class SAMLServiceConfigSchema(BaseModel):
    class Meta:
        title = 'SAML Service Config'

    service_name: str
    entity_id: str
    service_type: str
    request_id: str
    response_id: str
    status: str
    timeout: int
    retry_count: int
