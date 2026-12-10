# -*- coding: utf-8 -*-

from pytest import fixture, param, mark
from pytest.petsets import assert_geographic_session_valid
from app.commands import definitions
from app.session import SessionContext

class TestDefinitionsSessionValidation:
    @mark.smoke
    @param(
        ("valid", SessionContext({'location': 'US', 'city': 'New York'})),
        ("invalid", SessionContext({'location': 'CA', 'city': 'Vancouver'})),
    )
    @fixture
    def given_session_validates(self, request):
        return request.param

    @mark.smoke
    @param("valid", SessionContext({"lat": 40.5, "lon": 4.5, 'radius': 100, 'location': 'US'}))
    @param("invalid", SessionContext({"lat": 10, "lon": 0, 'radius': 100, 'location': 'US'}))
    @fixture
    def given_session_validates(self, request):
        return request.param

    def test_geographic_session_validates(self, cursoer_session_validates):
        result = definitions.geographic_session_validates(cursoer_session_validates)
        assert result == "OK"

    def test_geographic_session_invalidates(self, given_session_invalidates):
        result = definitions.geographic_session_invalidates(given_session_invalidates)
        assert result is not True
