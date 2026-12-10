from pydantic import BaseModel, Field
from datetime import datetime


class LicenseCreateParams(BaseModel):
    app_slug: str
    user_id: str | None = None
    tier: str = "standard"
    purchase_type: str = "one_time"
    stripe_customer_id: str | None = None
    stripe_payment_intent_id: str | None = None
    stripe_subscription_id: str | None = None
    max_activations: int = Field(3, ge=1, le=1000)
    expires_at: str | None = None
    metadata: dict | None = None


class LicenseValidateParams(BaseModel):
    key: str
    machine_fingerprint: str | None = None


class LicenseRevokeParams(BaseModel):
    key: str | None = None
    license_id: str | None = None
    reason: str | None = None


class LicenseActivateParams(BaseModel):
    key: str
    machine_fingerprint: str


class LicenseDeactivateParams(BaseModel):
    key: str
    machine_fingerprint: str


class LicenseGetParams(BaseModel):
    license_id: str


class LicenseListParams(BaseModel):
    app_slug: str | None = None
    user_id: str | None = None
    status: str | None = None
    page: int = Field(1, ge=1)
    per_page: int = Field(50, ge=1, le=200)


class LicenseDeactivateRequest(BaseModel):
    license_key: str
    device_id: str | None = None
    reason: str | None = None


class LicenseDeactivateResponse(BaseModel):
    success: bool
    remaining_activations: int
    max_activations: int


class LicenseOut(BaseModel):
    id: str
    user_id: str
    app_id: str
    key: str
    tier: str
    status: str
    purchase_type: str
    stripe_customer_id: str | None = None
    stripe_subscription_id: str | None = None
    machine_fingerprint: str | None = None
    max_activations: int
    activation_count: int
    purchased_at: datetime
    expires_at: datetime | None = None
    revoked_at: datetime | None = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
