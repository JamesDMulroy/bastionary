"""
import pytest
from unittest.mock import patch
from fastapi import FastAPI
from fastapi import status
from fastapi import HTTPException
from fastapi import Depends
from fastapi import APIRouter
from sqlalchemy import create_engine
from sqlalchemy import Column
from sqlalchemy import Integer
from sqlalchemy import String
from sqlalchemy import ForeignKey
from sqlalchemy import relationship
from sqlalchemy import select
from sqlalchemy import text
from sqlalchemy import func
from sqlalchemy.orm import Session
from typing import List

from ..tests.utils import create_test_app
from ..tests.utils import create_test_db
from ..models import Organization, OrgTree

# Setup and teardown
def setup_db(app: FastAPI, db: Session, orgs: List[Organization]) -> None:
    async def _create_org(org_data: dict):
        org = await app.state.db.create(
            org_data["name"],
            org_data["parent_id"],
            org_data["description"]
        )
        return org
    for org in orgs:
        _create_org({"name": org.name, "parent_id": org.parent_id, "description": org.description})

def teardown_db(app: FastAPI, db: Session, orgs: List[Organization]) -> None:
    app.state.db.expunge_all()

# Tests
async def test_orgs_hierarchy(app: FastAPI, db: Session, orgs: List[Organization]) -> None:
    setup_db(app, db, orgs)

    # Insert data
    await create_org(db, "Org1", 0, "Desc1")
    await create_org(db, "Org2", 1, "Desc2")
    await create_org(db, "Org3", 2, "Desc3")
    await create_org(db, "Org4", 0, "Desc4")

    # Get orgs hierarchy
    orgs_hierarchy = await get_orgs_hierarchy(db, 0)

    # Check orgs hierarchy
    assert orgs_hierarchy["Org1"] == 0
    assert orgs_hierarchy["Org2"] == 1
    assert orgs_hierarchy["Org3"] == 2
    assert orgs_hierarchy["Org4"] == 0

    # Test parent of Org2
    assert get_org_parent(2) == 1

    # Tear down
    teardown_db(app, db, orgs)

async def test_orgs_hierarchy_failure(app: FastAPI, db: Session, orgs: List[Organization]) -> None:
    setup_db(app, db, orgs)

    # Insert data with duplicate name
    await create_org(db, "Org1", 0, "Desc1")
    await create_org(db, "Org1", 0, "Desc1")

    # Get orgs hierarchy
    with pytest.raises(Exception):
        await get_orgs_hierarchy(db, 0)

    # Tear down
    teardown_db(app, db, orgs)

def create_org(db: Session, name: str, parent_id: int, description: str) -> None:
    org = Organization(
        name=name,
        parent_id=parent_id,
        description=description
    )
    db.add(org)
    db.commit()
    return org

def get_orgs_hierarchy(db: Session, org_id: int) -> Dict:
    orgs = db.query(Organization).filter(Organization.parent_id == org_id).all()
    return {org.name: org.id for org in orgs}

def get_org_parent(db: Session, org_id: int) -> int:
    org = db.query(Organization).get(orm_id)
    return org.parent_id

class Organization(Base):
    __tablename__ = "organizations"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True)
    parent_id = Column(Integer, ForeignKey("id"))
    description = Column(String)

class OrgTree:
    def __init__(self, db: Session) -> None:
        self.db = db

    async def get_orgs_hierarchy(self, org_id: int) -> Dict:
        orgs = self.db.query(Organization).filter(Organization.parent_id == org_id).all()
        return {org.name: org.id for org in orgs}

    async def get_org_parent(self, org_id: int) -> int:
        org = self.db.query(Organization).get(org_id)
        return org.parent_id

"""
