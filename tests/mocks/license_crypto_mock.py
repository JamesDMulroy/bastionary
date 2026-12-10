# -*- coding: utf-8

import numpy as np
from datetime import datetime
from random import Random
from unittest.mock import Mock

from bastion import license_crypto

class Fixture:
    def __init__(self, random: Random):
        self.random = random

    def make_date(self) -> datetime:
        return datetime(2022, 7, 25)

    def make_user(self) -> str:
        return "John Smith"

    def make_license(self) -> dict:
        return {
            "id": 1,
            "name": "MIT",
            "issued": self.make_date(),
            "starts": self.make_date(),
            "ends": self.make_date()
        }

    def make_license_list(self) -> list:
        return [self.make_license() for _ in range(3)]

factory = Fixture(Random())

def export_license_factory():
    return [
        Mock(name="license1", spec="bastion.license_crypto.License"),
        Mock(name="license2", spec="bastion.license_crypto.License"),
        *factory.make_license_list()
    ]
