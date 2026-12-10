OpenAPI-first public docs + official multi-language SDKs generator
============================================

# API Endpoints

## GET /users/{id}
GET /users/{id}

## POST /users
POST /users

## GET /users/{id}/comments
GET /users/{id}/comments

# Code Generation

## Python SDK
from bastion.apis.v1 import UsersApi
users_api = UsersApi(api_url="https://example.com/api")

# Java SDK
import io.bastion.v1.UsersApi;
UsersApi users_api = new UsersApi();

# Go SDK
import "github.com/bastion/v1/users"
users_api, err := users.NewUsersApi()
