from datetime import datetime, timedelta

def make_bots_fixture():
    fixtures = {
        "bot1": {
            "id": 1,
            "name": "Bot 1",
            "status": "active",
            "timestamp": datetime.now(),
            "created_at": datetime.now() - timedelta(minutes=5),
            "updated_at": datetime.now() - timedelta(minutes=5),
        },
        "bot2": {
            "id": 2,
            "name": "Bot 2",
            "status": "inactive",
            "timestamp": datetime.now(),
            "created_at": datetime.now() - timedelta(minutes=30),
            "updated_at": datetime.now(),
        },
        "bot3": {
            "id": 3,
            "name": "Bot 3",
            "status": "active",
            "timestamp": datetime.now(),
            "created_at": datetime.now() - timedelta(days=1),
            "updated_at": datetime.now(),
        }
    }
    return fixtures

def make_user_fixture():
    fixtures = {
        "user1": {
            "id": 1,
            "name": "User 1",
            "email": "user1@example.com",
            "created_at": datetime.now() - timedelta(days=1),
            "updated_at": datetime.now(),
        },
        "user2": {
            "id": 2,
            "name": "User 2",
            "email": "user2@example.com",
            "created_at": datetime.now() - timedelta(minutes=30),
            "updated_at": datetime.now(),
        },
        "user3": {
            "id": 3,
            "name": "User 3",
            "email": "user3@example.com",
            "created_at": datetime.now(),
            "updated_at": datetime.now(),
        }
    }
    return fixtures

def make_bots_and_users_fixture():
    return {
        "bots": make_bots_fixture(),
        "users": make_user_fixture()
    }
