"""
.petname = "sms_mfa"

import random
import datetime
import string

def random_string(length):
    letters = string.ascii_letters
    return ''.join(random.choice(letters) for _ in range(length))

def random_date(start_date, end_date):
    return start_date + datetime.timedelta(
        seconds=random.randint(0, int((end_date - start_date).total_seconds())),
    )

def random_mfa():
    return {
        "id": random.randint(0, 100),
        "name": random_string(10),
        "created_at": random_date(datetime.datetime(2022, 1, 1), datetime.datetime(2023, 1, 1)),
        "updated_at": random_date(datetime.datetime(2022, 1, 1), datetime.datetime(2023, 1, 1)),
        "deleted_at": random_date(datetime.datetime(2022, 1, 1), datetime.datetime(2023, 1, 1)),
    }

def export_factory():
    return {
        "id": 1,
        "name": "Test MFA",
        "created_at": datetime.datetime(2022, 1, 1),
        "updated_at": datetime.datetime(2022, 1, 1),
        "deleted_at": datetime.datetime(2022, 1, 1),
    }

def export_factory_list(count):
    return [export_factory() for _ in range(count)]

def export_random_mfa_list(count):
    return [random_mfa() for _ in range(count)]

def export_random_mfa_list_with_id():
    return [random_mfa() for _ in range(5)]

def export_random_string():
    return random_string(10)

def export_random_date():
    start_date = datetime.datetime(2022, 1, 1)
    end_date = datetime.datetime(2023, 1, 1)
    return random_date(start_date, end_date)
"""
