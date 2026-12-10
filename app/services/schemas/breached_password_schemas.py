from pydantic import BaseModel, Field
from typing import Optional

class BreachedPasswordRequest(BaseModel):
    type: str = Field(..., description="The type of request")
    username: str = Field(..., description="The username to check")
    password: str = Field(..., description="The password to check")
    url: str = Field(..., description="The URL of the site that was breached")
    source: str = Field(..., description="The source of the breach")

class BreachedPasswordResponse(BaseModel):
    id: str = Field(..., description="The unique identifier of the response")
    username: str = Field(..., description="The username that was breached")
    password: str = Field(..., description="The password that was breached")
    source: str = Field(..., description="The source of the breach")
    added: Optional[str] = Field(..., description="When the password was added to the database")

class BreachedPasswordConfig(BaseModel):
    max_age: int = Field(..., description="The maximum age of a password in days")
    max_urls: int = Field(..., description="The maximum number of URLs to check")
