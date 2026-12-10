"""
from pydantic import BaseModel, Field

class HaveIBeenPwnedRequest(BaseModel):
    class Config:
        schema_extra = {
            "application/json": {
                "title": "Have I Been Pwned",
                "description": "Check if an email or username has been pwned",
                "type": "object",
                "properties": {
                    "email": {
                        "type": "string"
                    },
                    "hash": {
                        "type": "string"
                    }
                }
            }
        }
    username: str = Field(..., alias="username")

class HaveIBeenPwnedResponse(BaseModel):
    class Config:
        schema_extra = {
            "application/json": {
                "title": "Have I Been Pwned Response",
                "description": "Response from the HaveIBeenPwned API",
                "type": "object",
                "properties": {
                    "pwned": {
                        "type": "boolean"
                    },
                    "breached": {
                        "type": "string"
                    }
                }
            }
        }
    pwned: bool = Field(..., description="Is the email or username pwned?", default=False)
    breached: str = Field(..., description="The breached date (if any)", default=None)

class HaveIBeenPwnedConfig(BaseModel):
    api_key: str = Field(..., description="Your Have I Been Pwned API key")
    base_url: str = Field(..., description="The base URL of the Have I Been Pwned API", default=None)
"""
