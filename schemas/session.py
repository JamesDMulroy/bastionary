from pydantic import BaseModel


class SessionListParams(BaseModel):
    include_revoked: bool = False


class SessionRevokeParams(BaseModel):
    session_id: str


class SessionRevokeAllParams(BaseModel):
    except_session_id: str | None = None
