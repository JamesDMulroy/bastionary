# presence.py


class PresenceRequest(BaseModel):
    user_id: int
    channel_id: str
    guild_id: str
    status: str

class PresenceUpdate(BaseModel):
    op: str
    user_id: int
    guild_id: str
    endpoint: str
    data: dict

class PresenceResponse(BaseModel):
    code: int
    guild_id: str
    user_id: int
    presence: dict
    seq: int

class PresenceConfig(BaseModel):
    headers: dict = {}
    auth: str = None
