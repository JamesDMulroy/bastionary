from pydantic import BaseModel


class SAMLMetadataParams(BaseModel):
    app_id: str | None = None


class SAMLLoginParams(BaseModel):
    app_id: str
    relay_state: str = ""


class SAMLAcsParams(BaseModel):
    saml_response: str
    relay_state: str = ""


class SAMLSloParams(BaseModel):
    app_id: str
    name_id: str
    session_index: str = ""


class SAMLConfigGetParams(BaseModel):
    app_id: str


class SAMLConfigUpdateParams(BaseModel):
    app_id: str
    idp_entity_id: str
    idp_sso_url: str
    sp_entity_id: str
    sp_acs_url: str
    idp_slo_url: str = ""
    idp_certificate: str = ""
    sp_slo_url: str = ""
    attribute_mapping: dict[str, str] | None = None
    enabled: bool = True
