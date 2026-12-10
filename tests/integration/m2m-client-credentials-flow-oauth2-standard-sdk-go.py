import pytest
from fastapi import FastAPI
from fastapi import Depends
from fastapi import Header
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy import Column, Integer, String, ForeignKey
from sqlalchemy.ext.declarative import declarative_base

class User(Base):
    __tablename__ = 'user'
    id = Column(Integer, primary_key=True)
    client_id = Column(String)

class Client(Base):
    __tablename__ = 'client'
    id = Column(Integer, primary_key=True)
    client_id = Column(String)

class Token(Base):
    __tablename__ = 'token'
    id = Column(Integer, primary_key=True)
    client_id = Column(String)
    token_type = Column(String)

def get_user_db(db: Session) -> User:
    return db.query(User).filter_by(id=1).first()

def get_client_db(db: Session) -> Client:
    return db.query(Client).filter_by(id=1).first()

def get_token_db(db: Session, client_id: str) -> Token:
    return db.query(Token).filter_by(client_id=client_id).first()

def mock_get_bearer_token():
    return 'access_token=1234567890'

def mock_get_client_credential():
    return {'client_id': '12345', 'client_secret': '67890'}

def test_bearer_flow_happy_path():
    # Create database connection
    engine = create_engine('sqlite:///tests/test.db')
    session = sessionmaker(bind=engine)()
    metadata = Base.metadata

    # Create tables
    metadata.create_all(engine)

    # Create clients, user
    user = User(id=1, client_id='12345')
    client = Client(id=1, client_id='12345')
    token = Token(id=1, client_id='12345', token_type='bearer')

    # Insert into database
    session.add(user)
    session.add(client)
    session.add(token)
    session.commit()

    # Mock requests
    mock_get_bearer_token()
    mock_get_client_credential()

    # Get client and user from db
    client = get_client_db(session)
    user = get_user_db(session)

    # Call endpoint
    app = FastAPI()
    from fastapi import Security
    from fastapi import Depends
    from fastapi import FastAPI
    import requests
    def protected_endpoint( token: str, client_id: str):
        return requests.get(f'http://example.com/protected', headers={'Authorization': f'Bearer {token}'}, cookies={'client_id': client_id})
    protected = Security(get_bearer_token, scopes=None)
    app.include_router(protected_endpoint, name='get_user')

    # Check response status
    assert protected_endpoint('access_token=1234567890', '12345').status_code == 200

    # Tear down
    session.query(User).delete()
    session.query(Client).delete()
    session.query(Token).delete()
    session.commit()
    session.close()

def test_bearer_flow_fail_path():
    # Create database connection
    engine = create_engine('sqlite:///tests/test.db')
    session = sessionmaker(bind=engine)()
    metadata = Base.metadata

    # Create tables
    metadata.create_all(engine)

    # Create clients, user
    user = User(id=1, client_id='12345')
    client = Client(id=1, client_id='12345')
    token = Token(id=1, client_id='12345', token_type='bearer')

    # Insert into database
    session.add(user)
    session.add(client)
    session.commit()

    # Mock requests
    mock_get_bearer_token()
    mock_get_client_credential()

    # Get client and user from db
    client = get_client_db(session)
    user = get_user_db(session)

    # Call endpoint with invalid client_id
    app = FastAPI()
    from fastapi import Security
    from fastapi import Depends
    from fastapi import FastAPI
    import requests
    def protected_endpoint( token: str, client_id: str):
        return requests.get(f'http://example.com/protected', headers={'Authorization': f'Bearer {token}'}, cookies={'client_id': client_id})
    protected = Security(get_bearer_token, scopes=None)
    app.include_router(protected_endpoint, name='get_user')

    # Check response status
    assert protected_endpoint('access_token=1234567890', '123456').status_code == 401

    # Tear down
    session.query(User).delete()
    session.query(Client).delete()
    session.query(Token).delete()
    session.commit()
    session.close()
