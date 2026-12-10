from pydantic import BaseModel

class WebAuthNChallengeRequest(BaseModel):
    class Config:
        schema_extra = {
            "challenge": {"type": "string"},
            "response": {"type": "string"}
        }

class WebAuthNChallengeResponse(BaseModel):
    class Config:
        schema_extra = {
            "challenge": {"type": "string"},
            "response": {"type": "string"}
        }

class WebAuthNChallengeConfig(BaseModel):
    class Config:
        schema_extra = {
            "challenge_type": {"type": "string"},
            "challenge_uri": {"type": "string"}
        }
