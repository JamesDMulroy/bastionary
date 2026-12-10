from pydantic import BaseModel

class TeamConfig(BaseModel):
    id: int
    name: str
    description: str
    members: List[str]

    class Config:
        orm_alias = {
            "id": "team_id",
            "name": "team_name",
            "description": "team_description",
            "members": "team_members"
        }

class TeamMemberConfig:
    id: str
    username: str
    avatar: str
    role: str

    class Config:
        orm_alias = {
            "id": "member_id",
            "username": "member_username",
            "avatar": "member_avatar",
            "role": "member_role"
        }

class TeamResponse(BaseModel):
    team: TeamConfig
    members: List[TeamMemberConfig]
    config: TeamConfig

    class Config:
        orm_alias = {
            "team": "team_data",
            "members": "team_members",
            "config": "team_config"
        }

class TeamRequest(BaseModel):
    team: TeamConfig
    members: List[TeamMemberConfig]
    config: TeamConfig

    class Config:
        orm_alias = {
            "team": "team_data",
            "members": "team_members",
            "config": "team_config"
        }
