import pytest
import datetime

from .models import PasswordHistory

class TestPasswordHistoryIntegration:
    def test_password_history_max_age_success(self, session):
        # create password history entry with max age 10
        max_age = 10
        user = session.add(
            "password_history",
            {
                "username": "test_user",
                "password": "test_password",
                "max_age": max_age
            }
        )
        
        # check that password has been rotated
        new_password = "new_password"
        session.add(
            "password_history",
            {
                "username": "test_user",
                "password": new_password,
                "max_age": max_age
            }
        )
        
        # check that password history contains two entries
        history = session.query("password_history").where("username='test_user'").get()
        assert history["password_history"] == 2
        
    def test_password_history_max_age_failure(self, session):
        # create password history entry with max age 5
        max_age = 5
        user = session.add(
            "password_history",
            {
                "username": "test_user",
                "password": "test_password",
                "max_age": max_age
            }
        )
        
        # try to add new password history entry with max age 5
        new_password = "new_password"
        with pytest.raises(Exception):
            session.add(
                "password_history",
                {
                    "username": "test_user",
                    "password": new_password,
                    "max_age": max_age
                }
            )
