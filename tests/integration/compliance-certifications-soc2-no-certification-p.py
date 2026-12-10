# -*- coding: utf-8 -*-

from __future__ import unicode_literals

import json
import pytest
from ast import literal_eval
from unittest import mock

from app.models import Compliance

def test_compliance_certificate_generation():
    mock_client = mock.Mock()

    certificate = Compliance().generate(mock_client)

    # Check if the certificate is in the correct format
    assert isinstance(certificate, dict)
    assert certificate['certificate_id'] == 'CERT-12345'
    assert certificate['status'] == 'active'
    assert certificate['certificate_date'] == '2019-02-02'

    # Check the certificate content matches expected JSON
    expected_json = {
        'certificate_id': 'CERT-12345',
        'status': 'active',
        'certificate_date': '2019-02-02',
        'certification': 'SOC2',
        'scope': 'Production'
    }
    assert certificate == expected_json

def test_compliance_certificate_generation_failure():
    mock_client = mock.Mock(side_effect=Exception('test error'))

    with pytest.raises(Exception):
        Compliance().generate(mock_client)
