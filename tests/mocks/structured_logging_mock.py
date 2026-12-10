"""Structured logging factory for Bastionary module.

Exports functions that produce realistic test fixtures for structured logging.
"""

import random
import datetime
from dataclasses import dataclass

@dataclass
class LogEntry:
    timestamp: str
    level: str
    message: str

def factory():
    return [
        LogEntry(
            timestamp="2022-03-01 12:00:00", 
            level="INFO", 
            message="Something happened"
        ),
        LogEntry(
            timestamp="2022-03-02 14:00:00", 
            level="ERROR", 
            message="Something went wrong"
        ),
        LogEntry(
            timestamp="2022-03-03 16:00:00", 
            level="DEBUG", 
            message="Debug message"
        ),
    ]
