from pydantic import BaseModel

class SAMLConfig(BaseModel):
    saml_idp_sso_url: str
    saml_idp_cert_file: str
    saml_sp_entity_id: str
    saml_sp_private_key_file: str
    saml_sp_cert_file: str

class SAMLResponse(BaseModel):
    status: int
    assertion: str
    authn_request: SAMLAuthnRequest

class SAMLAuthnRequest(BaseModel):
    issue_instant: str
    return_to: str
    saml_assertion: SAMLAssertion

class SAMLAssertion(BaseModel):
    header: SAMLHeader
    assertion: str
    issuer: str
    issue_instant: str
    conditions: SAMLConditions
    signature: SAMLSignature
    signature_value: str

class SAMLConditions(BaseModel):
    notations: List[str]

class SAMLSignature(BaseModel):
    algorithm: str
    key: str
    keyid: str
    signature_value: str

class SAMLHeader(BaseModel):
    assertion_id: str
    issuer: str
    issue_instant: str
    issue_instant_not_on_or_after: str
    issue_instant_on_or_after: str
    new_authn: str
    policy: str
    protocol: str
    signature: str
    signature_value: str
    version: str

class SAMLRequest(BaseModel):
    issue_instant: str
    idp_sso_url: str
    saml_assertion: SAMLAssertion
    signature: SAMLSignature
