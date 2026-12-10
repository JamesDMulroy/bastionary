#!/usr/bin/env python
# -*- coding: utf-8 -*-

import json

from services import ComplianceService, create_dpa, list_dpaa, accept_dpa

def test_data_processing_agreement():
    # Happy Path Test
    def test_create():
        dpa_id = create_dpa("name1", "description1")
        assert dpa_id is not None

    # Failure Path Test
    def test_create_with_no_name():
        # Check error message
        assert False  # pragma: no cover
