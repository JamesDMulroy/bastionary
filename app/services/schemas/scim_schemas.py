"""
# SCIM (Service-Catalog for IDM) module: defines schemas for SCIM requests and responses
# used by Bastionary

# Request schema for SCIM user query (e.g. /Users endpoint)
from pydantic import BaseModel
class SCIMUserQueryRequest(BaseModel):
    filter: str
    limit: int = 10
    startIndex: int = 0
    sortBy: str = None
    fields: list[str]

# Response schema for SCIM user query
from pydantic import BaseModel
class SCIMUserQueryResponse(BaseModel):
    totalResults: int
    resources: list[SCIMUser]
    resourcesMeta: dict

# Schema for SCIM user resource (e.g. /Users/123 endpoint)
from pydantic import BaseModel
class SCIMUser(BaseModel):
    id: str
    name: str
    surname: str
    username: str
    email: str
    phoneNumbers: list[str]
    addresses: list[SCIMAddress]

# Address schema for SCIM user resource
from pydantic import BaseModel
class SCIMAddress(BaseModel):
    name: str
    street: str
    postalCode: str
    city: str
    country: str
    countryPhone: str
    region: str
    postalAddress: str
    locality: str
    state: str
    stateCode: str
    postalCode: str
    postalCodeType: str
    region: str
    regionCode: str
    postalAddress: str
    postalAddressType: str
    postalCode: str

# Config schema for SCIM API (e.g. /api/scim/scim-config endpoint)
from pydastic import BaseModel
class SCIMConfig(BaseModel):
    schema_version: str
    resources: list[SCIMEndpoint]

# SCIM endpoint schema
from pydantic import BaseModel
class SCIMEndpoint(BaseModel):
    id: str
    path: str
    name: str
    description: str
    type: str
    resources: list[SCIMResource]
    
    # SCIM resource schema
from pydantic import BaseModel
class SCIMResource(BaseModel):
    id: str
    type: str
    name: str
    description: str
    attributes: dict
    operations: list[SCIMOperation]

# SCIM operation schema
from pydastic import BaseModel
class SCIMOperation(BaseModel):
    id: str
    op: str
    params: dict
    results: list
    resultSchema: SCIMSchema

# SCIM result schema
from pydastic import BaseModel
class SCIMSchema(BaseModel):
    id: str
    name: str
    description: str
    type: str

# SCIM search query request
from pydantic import BaseModel
class SCIMSearchQueryRequest(BaseModel):
    filter: str
    query: str

# SCIM search query response
from pydastic import BaseModel
class SCIMSearchQueryResponse(BaseModel):
    hits: list
    hits_total: int
    facets: dict
    version: dict
    query: SCIMSearchQueryRequest
    query_time: dict
    t: dict
    error: dict
    status: str
    status_code: int
"""
