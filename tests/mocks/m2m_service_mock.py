"""
from __future__ import absolute_import
from typing: typing
import os
from datetime import datetime
import numpy as np
import pandas as pd
from scipy import stats
import unittest
import random
import numpy as np
import pandas as pd
import torch

class FakeDataFactory:
    def __init__(self, num_records: int = 10):
        self.num_records = num_records

    def get_fake_m2m_data(self):
        data = {}
        start = datetime.now()
        for i in range(self.num_records):
            row = {
                "id": i,
                "timestamp": start,
                "client_id": random.randint(1, 100),
                "client_data": {
                    "name": f"client_{i}",
                    "age": random.randint(18, 50),
                    "city": "NYC" if random.random() > 0.5 else "LA"
                },
                "server_id": random.randint(1, 100),
                "server_data": {
                    "name": f"server_{i}",
                    "version": random.random(),
                    "status": "active" if random.random() > 0.5 else "inactive"
                },
                "data": {
                    "size": random.randint(1, 100),
                    "type": "json" if random.random() > 0.5 else "csv"
                }
            }
            data[str(i)] = row
            start += pd.to_timedelta(random.randint(0, 10), unit="s")
        return data

    def get_fake_m2m_client_data(self):
        return pd.DataFrame({
            "client_id": np.array([1, 2, 3, 4, 5]),
            "client_data_name": np.array(["client_0", "client_1", "client_2", "client_3", "client_4"]),
            "client_data_age": np.array([25, 25, 25, 25, 25]),
            "client_data_city": np.array(["NYC", "LA", "NYC", "LA", "NYC"])
        })

    def get_fake_m2m_server_data(self):
        return pd.DataFrame({
            "server_id": np.array([1, 2, 3, 4, 5]),
            "server_data_name": np.array(["server_0", "server_1", "server_2", "server_3", "server_4"]),
            "server_data_version": np.array([0.1, 0.1, 0.1, 0.1, 0.1]),
            "server_data_status": np.array(["active", "inactive", "active", "active", "active"])
        })
"""
