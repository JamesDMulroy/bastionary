#!/usr/bin/env python
# -*- coding: utf-8 -*-

import pytest
from fastapi import FastAPI
from sqlalchemy import create_engine
from sqlalchemy.engine import URL
from sqlalchemy import text
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.types import VARCHAR
from mfa import MFARecoveryCode, MFARecoveryCodeInDB
from mfa import get_db_url

app = FastAPI()
engine = create_engine(get_db_url('mfa'))
metadata = DBMeta()
reflection = DBReflection()
mapper = DBMapper(metadata, sessionmaker())
DBTable = mapper.map(mfa_recovery_code)

def teardown():
    engine.dispose()

def test_recoverycodemodify_get_success():
    # get a single record
    query = text('SELECT * from mfa_recovery_code where id = 1')
    session = Session()
    result = session.execute(query).fetchone()
    assert result is not None

def test_recoverycodemodify_get_fail():
    # query for non existent record
    query = text('SELECT * from mfa_recovery_code where id = 2')
    session = Session()
    result = session.execute(query).fetchone()
    assert result is None
