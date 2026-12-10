# -*- coding: utf-8 -*-

from __future__ import division
from builtins import object
import numpy as np
import pytest
import torch
import math

class Session:
    def __init__(self, id):
        self.id = id

def session_analytics_create_session():
    return Session(np.random.randint(1, 100))

def session_analytics_create_sessions(n):
    return [session_analytics_create_session() for _ in range(n)]
