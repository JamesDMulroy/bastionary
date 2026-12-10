#!/usr/bin/env python
from __future__ import absolute_import

import numpy as np
import torch
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split

class AccountLockout:
    def __init__(self, user_id, timestamp, account):
        self.user_id = user_id
        self.timestamp = timestamp
        self.account = account

    def get_features(self):
        return {
            'user_id': np.array([self.user_id]),
            'timestamp': np.array([self.timestamp]),
            'account': np.array([self.account])
        }

class AccountLockoutFactory:
    def create_account_lockout(self, user_id, timestamp, account):
        return AccountLockout(user_id, timestamp, account)

    def create_account_lockouts(self, n):
        return [AccountLockoutFactory.create_account_lockout(1, 1, 'account1'),
               AccountLockoutFactory.create_account_lockout(2, 2, 'account2'),
               ]

    def create_features(self, n):
        return [self.create_account_lockout(1, 1, 'account1').get_features(),
                self.create_account_lockout(2, 2, 'account2').get_features(),
                ]

    def get_data(self, n):
        return {
            'account_lockouts': self.create_account_lockouts(n),
            'features': self.create_features(n)
        }
