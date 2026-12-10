# -*- coding: utf-8

import pytest

from metrics import SessionAnalytics
from session_analytics import SessionAnalyticsSession
from prometheus_metrics import Counter, Summary

def test_session_analytics_happy_path():
    session = SessionAnalyticsSession()
    counter = Counter('session_analytics_counter', 'Session analytics counter')
    summary = Summary('session_analytics_summary', 'Session analytics summary')
    session.register_counter(counter)
    session.register_summary(summary)
    assert len(session.get_counters()) == 1
    assert len(session.get_summaries()) == 1

def test_session_analytics_empty_counter():
    session = SessionAnalyticsSession()
    counter = Counter('session_analytics_counter', 'Session analytics counter')
    session.register_counter(counter)
    with pytest.raises(KeyError):
        session.get_counters()[0].get_value()
