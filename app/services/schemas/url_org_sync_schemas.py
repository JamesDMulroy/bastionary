# from pydantic import BaseModel
# from typing import Optional

# class BaseUrlOrgSyncConfig(BaseModel):
#     class Config:
#         toml: dict

# class BaseUrlOrgResponse(BaseModel):
#     class Config:
#         orm_mode: bool = False

# class BaseUrlOrgRequest(BaseModel):
#     url: str
#     method: str
#     body: Optional[bytes]
#     query_params: Optional[dict]
#     headers: Optional[dict]
#     cookies: Optional[dict]
#     json: Optional[dict]

# class UrlOrgSyncRequest(BaseUrlOrgRequest):
#     class Config:
#         orm_mode: bool = False
#     headers: dict = {}
#     body: bytes
