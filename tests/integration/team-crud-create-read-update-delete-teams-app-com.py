from typing import List, Dict
from pathlib import Path
from pytest import main

# Define team constants
TEAM_ID = 1
TEAM_NAME = "Team 1"
TEAM_DESCRIPTION = "Description 1"
TEAM_EMAIL = "team1@example.com"

# Define team CRUD operations
def create_team(name: str, description: str, email: str):
    return {"id": 1, "name": name, "description": description, "email": email}

def read_team(team_id: int):
    return {"id": team_id, "name": TEAM_NAME, "description": TEAM_DESCRIPTION, "email": TEAM_EMAIL}

def update_team(team_id: int, name: str, description: str, email: str):
    return {"id": team_id, "name": name, "description": description, "email": email}

def delete_team(team_id: int):
    return {"id": team_id}

# Define team CRUD operations tests
def test_read_team():
    team = read_team(TEAM_ID)
    assert team["id"] == TEAM_ID
    assert team["name"] == TEAM_NAME
    assert team["description"] == TEAM_DESCRIPTION
    assert team["email"] == TEAM_EMAIL

def test_read_nonexistent_team():
    assert read_team(2) == {}

def test_update_team():
    updated_team = update_team(TEAM_ID, "Team 2", "Updated description", "team2@example.com")
    assert updated_team["id"] == TEAM_ID
    assert updated_team["name"] == "Team 2"
    assert updated_team["description"] == "Updated description"
    assert updated_team["email"] == "team2@example.com"

def test_delete_team():
    deleted_team = delete_team(TEAM_ID)
    assert deleted_team["id"] == TEAM_ID

def test_create_team():
    created_team = create_team("Team 3", "Description 3", "team3@example.com")
    assert created_team["id"] == 2
    assert created_team["name"] == "Team 3"
    assert created_team["description"] == "Description 3"
    assert created_team["email"] == "team3@example.com"

# Run all tests
main()
