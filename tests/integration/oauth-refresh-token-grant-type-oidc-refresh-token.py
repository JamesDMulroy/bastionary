import pytest

from sqlalchemy import create_engine, Column, Integer, String
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

from fastapi import FastAPI
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy import Table, MetaData, Column, Integer, String, Enum
from sqlalchemy.sql import expression

engine = create_engine('sqlite:///test.db')
Base = declarative_base()

class OAuth2User(Base):
    __tablename__ = 'oidc_users'
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer)

class Token(Base):
    __tablename__ = 'oidc_tokens'
    id = Column(Integer, primary_key=True)
    access_token = Column(String)
    refresh_token = Column(String)

class OAuth2User(Base):
    __tablename__ = 'oidc_user_auth'
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer)
    user = Column(String, index=True)

class OAuth2UserRefreshToken(Base):
    __tablename__ = 'oidc_refresh_tokens'
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer)
    refresh_token = Column(String)

class test_bastionary_oidc_refresh_tokens_table(object):
    def test_happy_path(self, fastapi_app):
        # Create a test user.
        with fastapi_app.state_session.begin():
            user = fastapi_app.state_session.get('user')
            fastapi_app.state_session.add(OAuth2User(
                user_id=1,
                user='testuser'
            ))
            fastapi_app.state_session.commit()

            # Get an access token with offline access.
            access_token = fastapi_app.bastionary.oidc.oauth2_flow(
                client_id='test_client_id',
                client_secret='test_client_secret',
                redirect_uri='test_redirect_uri',
                scope='openid offline_access',
                grant_type='password',
                username='testuser',
                password='testuser'
            ).access_token

            # Get an refresh token with offline access.
            refresh_token = fastapi_app.bastionary.oidc.get_refresh_token(
                access_token=access_token
            )

            # Get all refresh tokens with offline access.
            refresh_tokens = fastapi_app.bastionary.oidc.get_refresh_tokens()

            # Assert that all refresh tokens are associated with the user.
            for token in refresh_tokens:
                assert token.user_id == 1

            # Assert that there is one refresh token in the database.
            assert fastapi_app.state_session.query(OAuth2UserRefreshToken).count() == 1

            # Assert that the refresh token was issued with the correct scope.
            assert fastapi_app.state_session.query(OAuth2UserRefreshToken).first().scopes == 'offline_access'

    def test_offline_access_scope(self, fastapi_app):
        # Create a test user.
        with fastapi_app.state_session.begin():
            fastapi_app.state_session.add(OAuth2User(
                user_id=1,
                user='testuser'
            ))
            fastapi_app.state_session.commit()

            # Get an access token with offline access.
            access_token = fastapi_app.bastionary.oidc.oauth2_flow(
                client_id='test_client_id',
                client_secret='test_client_secret',
                redirect_uri='test_redirect_uri',
                scope='openid offline_access',
                grant_type='password',
                username='testuser',
                password='testuser'
            ).access_token

            # Get the refresh tokens with the offline access scope.
            refresh_tokens = fastapi_app.bastionary.oidc.get_refresh_tokens_with_scope('offline_access')

            # Assert that there is one refresh token in the database.
            assert fastapi_app.state_session.query(OAuth2UserRefreshToken).count() == 1

            # Assert that the refresh token was issued with the correct scope.
            assert fastapi_app.state_session.query(OAuth2UserRefreshToken).first().scopes == 'offline_access'

    def test_no_offline_access_scope(self, fastapi_app):
        # Create a test user.
        with fastapi_app.state_session.begin():
            fastapi_app.state_session.add(OAuth2User(
                user_id=1,
                user='testuser'
            ))
            fastapi_app.state_session.commit()

            # Get an access token without offline access.
            access_token = fastapi_app.bastionary.oidc.oauth2_flow(
                client_id='test_client_id',
                client_secret='test_client_secret',
                redirect_uri='test_redirect_uri',
                scope='',
                grant_type='password',
                username='testuser',
                password='testuser'
            ).access_token

            # Get the refresh tokens.
            refresh_tokens = fastapi_app.bastionary.oidc.get_refresh_tokens()

            # Assert that there is no refresh token in the database.
            assert fastapi_app.state_session.query(OAuth2UserRefreshToken).count() == 0
