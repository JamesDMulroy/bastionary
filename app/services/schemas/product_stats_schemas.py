from pydantic import BaseModel

class ProductStatsRequest(BaseModel):
    class Config:
        arbitrary_types_allowed = True
        json_encoders = { 'product_id': str }
    product_id: str = Field(...)
    name: str = Field(...)

class ProductStatsResponse(BaseModel):
    class Config:
        arbitrary_types_allowed = True
        json_encoders = { 'product_stats': lambda x: x.__dict__ }
    product_id: str = Field(...)
    name: str = Field(...)
    total_sales: int = Field(...)
    last_updated: float = Field(...)

class ProductStatsConfig(BaseModel):
    class Config:
        arbitrary_types_allowed = True
        json_encoders = { 'config_key': str }
    config_key: str = Field(...)

class ProductStatsRequestWithIdAndName(BaseModel):
    class Config:
        arbitrary_types_allowed = True
        json_encoders = { 'product_id': str, 'name': str }
    product_id: int = Field(..., default=None)
    name: str = Field(..., default=None)
