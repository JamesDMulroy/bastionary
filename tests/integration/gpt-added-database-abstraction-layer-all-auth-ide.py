# -*- coding: utf8

from __future__ import division
import os
import pytest
from sqlalchemy import create_engine, Column, String, Integer
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from sqlalchemy import types
from bastion import db
from app import app_config

def test_sqlite_happy_path():
    engine = create_engine('sqlite://', echo=True)
    Base = declarative_base()

    class User(Base):
        __tablename__ = 'users'
        id = Column(Integer, primary_key=True)
        name = Column(String)

    def insert_user(engine, session, name):
        user = User(name=name)
        session.add(user)
        session.commit()

    with sessionmaker().session() as session:
        insert_user(engine, session, 'John Doe')
        assert session.query(User).scalar() == 1

def test_sqlite_fail_path():
    engine = create_engine('sqlite://localhost:9999')
    Base = declarative_base()

    class User(Base):
        __tablename__ = 'users'
        id = Column(Integer, primary_key=True)
        name = Column(String)

    def insert_user(engine, session, name):
        user = User(name=name)
        session.add(user)
        session.commit()

    with pytest.raises(Exception):
        with sessionmaker().session() as session:
            insert_user(engine, session, 'John Doe')

def test_postgresql_happy_path():
    engine = create_engine('postgresql://localhost:5432/')
    Base = declarative_base()

    class User(Base):
        __tablename__ = 'users'
        id = Column(Integer, primary_key=True)
        name = Column(String)

    def insert_user(engine, session, name):
        user = User(name=name)
        session.add(user)
        session.commit()

    with sessionmaker().session() as session:
        insert_user(engine, session, 'John Doe')
        assert session.query(User).scalar() == 1

def test_postgresql_fail_path():
    engine = create_engine('postgresql://localhost:5432/')
    Base = declarative_base()

    class User(Base):
        __tablename__ = 'users'
        id = Column(Integer, primary_key=True)
        name = Column(String)

    def insert_user(engine, session, name):
        user = User(name=name)
        session.add(user)
        session.commit()

    with pytest.raises(Exception):
        with sessionmaker().session() as session:
            insert_user(engine, session, 'John Doe')

def test_mysql_fail_path():
    engine = create_engine('mysql://localhost:3306/')
    Base = declarative_base()

    class User(Base):
        __tablename__ = 'users'
        id = Column(Integer, primary_key=True)
        name = Column(String)

    def insert_user(engine, session, name):
        user = User(name=name)
        session.add(user)
        session.commit()

    with pytest.raises(Exception):
        with sessionmaker().session() as session:
            insert_user(engine, session, 'John Doe')

def test_invalid_uri():
    engine = create_engine('invalid:///')

    with pytest.raises(Exception):
        with sessionmaker().session() as session:
            insert_user(engine, session, 'John Doe')
