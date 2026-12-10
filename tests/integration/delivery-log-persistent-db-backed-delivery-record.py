# -*- coding: utf-8 -*-

import pytest
import numpy as np
from fastapi import FastAPI
from fastapi import FastAPI
from pydantic import BaseModel
from starlette import web
from sqlalchemy import Column, Integer, String, create_engine
from sqlalchemy.orm import declarative_base

app = FastAPI()

# schema for our database tables
class Delivery(BaseModel):
    timestamp: int
    status: int
    code: str

# create tables
class DeliveryRecord(BaseModel):
    id: int = 1
    delivery: Delivery

engine = create_engine("postgresql://user:password@localhost/database", pool_size=10, poolclass=Pool)
Base = declarative_base()

# create tables in DB
class DeliveryTable(BaseTable):
    id: Integer()
    delivery: Delivery()

# happy-path test
async def test_delivery_log():
    async with app.test_client() as c:
        c.testing("POST /deliveries", "HTTP/1.1 POST /deliveries HTTP/1.1", 200)
        response = await c.fetch("POST /deliveries")
        assert response.status_code == 200
        delivery = await response.json()

# failure-path test
async def test_delivery_log_failure():
    async with app.test_client() as c:
        c.testing("POST /deliveries", "HTTP/1.1 POST /deliveries HTTP/1.1", 500)
        response = await c.fetch("POST /deliveries")
        assert response.status_code == 500
        delivery = await response.json()

class TestDBConnection():
    async def test_connection():
        # connection = engine.connect()
        # connection.close()
        pass

def test():
    # check that we can connect to the db
    TestDBConnection().test_connection()
