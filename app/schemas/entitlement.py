from pydantic import BaseModel


class EntitlementCheckParams(BaseModel):
    product_id: str
    feature_key: str
    user_id: str | None = None


class EntitlementListParams(BaseModel):
    product_id: str
    tier: str | None = None


class EntitlementSetParams(BaseModel):
    product_id: str
    feature_key: str
    tier: str
    enabled: bool = True
    limit_value: int | None = None
    description: str | None = None


class EntitlementOverrideParams(BaseModel):
    user_id: str
    feature_key: str
    enabled: bool = True
    limit_value: int | None = None
    reason: str | None = None
