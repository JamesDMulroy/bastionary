import logging

logger = logging.getLogger(__name__)

class WebhookReplayRequest(BaseModel):
    class Config:
        orm_replay_id: int
        orm_replay_name: str
        orm_replay_type: str

class WebhookReplayResponse(BaseModel):
    id: int
    name: str
    type: str
    status: str
    replay_data: bytes

class WebhookReplayConfig(BaseModel):
    max_replays: int
    max_replay_size: int
