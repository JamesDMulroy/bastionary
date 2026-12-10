from pydantic import BaseModel

class CustomClaimRequest(BaseModel):
    class Config:
        orm_model = CustomClaimORM

    id: str
    name: str
    description: str

class CustomClaimResponse(BaseModel):
    class Config:
        orm_model = CustomClaimORM

    id: str
    name: str
    description: str

    class Config:
        orm_model = CustomClaimORM

    class Meta:
        example = {
            "id": "123e456",
            "name": "My Claim",
            "description": "This is my claim"
        }

class CustomClaimORM(BaseModel):
    class Meta:
        orm_table = "custom_claims"

    id: str = Field(unique=True)
    name: str
    description: str
