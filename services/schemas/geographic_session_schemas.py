# -*- coding: utf-8 -*-
from pydantic import BaseModel

class GeographicSessionRequest(BaseModel):
    location: str
    start_time: str
    end_time: str

class GeographicSessionResponse(BaseModel):
    id: str
    location: str
    start_time: str
    end_time: str

class GeographicSessionConfig(BaseModel):
    max_entries: int
    max_results: int
    timezone: str
    location: str
    start_time: str
    end_time: str
