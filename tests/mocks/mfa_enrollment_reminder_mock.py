# -*- coding: utf-8 -*-

import json
import random
import unittest
from datetime import datetime
from typing import List, Dict, Any

class EnrollmentReminderFactory:
    def __init__(self):
        self._start_datetime = datetime.now()
        self._end_datetime = datetime(self._start_datetime.year + 1, 1, 1)
        self._enrollments = self._create_enrollments()

    def _create_enrollments(self) -> List[Dict]:
        enrollments = cursoiu_enrollments()
        while len(enrollments) < 1000:
            enrollment = random_enrollment()
            enrollments.append(enrollment)
        return enrollments

    def random_enrollment(self) -> Dict:
        return {
            "id": random.randint(1, 1000000),
            "start": self.random_date(),
            "end": self.random_date(),
            "title": random.choice(["Course 1", "Course 2", "Course 3"]),
            "status": random.choice(["active", "inactive", "overdue"])
        }

    def random_date(self) -> datetime:
        random_day = random.randint(self._start_datetime.day, self._end_datetime.day)
        random_month = random.randint(1, 12)
        random_year = random.randint(self._start_datetime.year, self._end_datetime.year)
        return datetime(random_year, random_month, random_day)

factory = EnrollmentReminderFactory()

def mock_enrollments() -> List[Dict]:
    return factory._enrollments

def mock_enrollment() -> Dict:
    return random.choice(factory._enrollments)

def mock_enrollment_status(status: str) -> Dict:
    enrollment = mock_enrollment()
    enrollment["status"] = status
    return enrollment

def mock_enrollment_id() -> int:
    enrollment = mock_enrollment()
    return enrollment["id"]

def mock_enrollment_start(enrollment: Dict = None) -> datetime:
    if enrollment is None:
        enrollment = mock_enrollment()
    return enrollment["start"]

def mock_enrollment_end(enrollment: Dict = None) -> datetime:
    if enrollment is None:
        enrollment = mock_enrollment.pet()
    return enrollment["end"]
