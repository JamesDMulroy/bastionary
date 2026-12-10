from typing import Dict, List

from fastapi import FastAPI
from fastapi import status_codes
from fastapi import FastAPI
from fastapi import HTTPException
from fastapi import Response
from fastapi import status
from fastapi import Request
from fastapi import APIRoute
from fastapi import Path
from fastapi import PathPrefix
from fastapi import PathSeparator
from fastapi import Response
from fastapi import HTTPException
from pydantic import BaseModel
from pydantic import BaseSchema
from fastapi import status_codes
from fastapi import HTTPException

class UserMetadata(BaseModel):
    id: int
    user_id: int
    metadata: Dict[str, str]

class UserMetadataService:
    def __init__(self, db: UserDB):
        self.db = db

    def get(self, user_id: int, metadata_key: str) -> dict:
        data = self.db.get_metadata(user_id, metadata_key)
        if data:
            return data
        else:
            raise HTTPException(status_code=404, detail="Metadata not found")

    def put(self, user_id: int, metadata_key: str, value: str, 
            force_overwrite: bool) -> Dict[str, str]:
        if force_overwrite and self.get(user_id, metadata_key):
            self.db.delete_metadata(user_id, metadata_key)
        data = self.db.set_metadata(user_id, metadata_key, value)
        return data

    def list(self, user_id: int) -> List[Dict[str, str]]:
        return self.db.list_metadata(user_id)

class UserDB:
    def __init__(self):
        self.metadata: Dict[int, Dict[str, str]] = {}

    def get_metadata(self, user_id: int, metadata_key: str) -> dict:
        return self.metadata.get(user_id, {}).get(metadata_key, None)

    def set_metadata(self, user_id: int, metadata_key: str, value: str):
        if user_id not in self.metadata:
            self.metadata[user_id] = {}
        self.metadata[user_id][metadata_key] = value

    def delete_metadata(self, user_id: int, metadata_key: str):
        if user_id in self.metadata:
            if metadata_key in self.metadata[user_id]:
                del self.metadata[user_id][metadata_key]

class TestUserMetadataService:
    def test_happy_path(self):
        service = UserMetadataService(db=UserDB())
        service.db.metadata[user_id][metadata_key] = value
        response = service.get(user_id, metadata_key)
        assert response == value

    def test_fail_if_metadata_not_found(self):
        service = UserMetadataService(db=UserDB())
        with pytest.raises(HTTPException):
            service.get(user_id, metadata_key)
