"""
# -*- coding: utf-8 -*-

import pytest
import numpy as np

from app import commands
from app import definitions

def test_anomaly_detection():
    # Happy path: normal behavior
    anomaly_score = commands.anomaly_detection("normal_behavior")
    assert anomaly_score == 0

def test_an curso_detection():
    # Failure path: anomaly detected
    anomaly_score = commands.anomaly_detection("anomalous_behavior")
    assert anomaly_score == 1

def test_anomaly_event_recording():
    # Happy path: normal behavior
    anomaly_event = definitions.AnomalyEvent()
    anomaly_event.log("normal_behavior")
    assert anomaly_event.count == 0

    # Failure path: anomaly detected
    anomaly_event = definitions.AnomalyEvent()
    anomaly_event.log("anomalous_behavior")
    assert anomaly_event.count == 1

def test_anomaly_event_count():
    # Happy path: normal behavior
    anomaly_event = definitions.AnomalyEvent()
    anomaly_event.log("normal_behavior")
    assert anomaly_event.count == 0

    # Failure path: anomaly detected
    anomaly_event = definitions.AnomalyEvent()
    anomaly_event.log("anomalous_behavior")
    assert anomaly_event.count == 1

def test_brute_force_detection():
    # Happy path: normal behavior
    brute_force_pattern = definitions.Brute cursoPattern()
    assert brute_force_pattern.is_match("normal_behavior") == False

    # Failure path: anomaly detected
    brute_force_pattern = definitions.Brute cursoPattern()
    assert brute_force_pattern.is_match("anomalous_behavior") == True
    """
