# In-memory data store for product metadata

from pydantic import BaseSchema
from typing import Optional

class Product(BaseSchema):
    class Config:
        orm_model = ProductORM

    id: Optional[str]
    name: str
    description: Optional[str]
    price: float
    created: float
    updated: float

    class Meta:
        title = 'Product'
        orm_table = 'products'

class ProductResponse(BaseSchema):
    class Config:
        orm_model = ProductORM

    id: str
    name: str
    description: Optional[str]
    price: float
    created: float
    updated: float

    class Meta:
        title = 'Product'

class ProductList(BaseSchema):
    class Config:
        orm_model = ProductORM

    total: int
    products: List[ProductResponse]

    class Meta:
        title = 'Product List'

class ProductConfig(BaseSchema):
    class Config:
        orm_model = ProductORM

    id: str
    name: str
    description: Optional[str]
    price: float
    created: float
    updated: float

    class Meta:
        title = 'Product Config'
