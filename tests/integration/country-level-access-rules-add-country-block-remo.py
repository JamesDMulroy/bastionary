#!/usr/bin/env python
# -*- coding: utf-8 -*-

import os
import pytest
import services.access_control
import services.access_control.country_access_rule

# Test country blocking

def test_add_country_block():
    # Given
    country_id = "US"
    reason = "Test reason"
    result = services.access_control.add_country_block(country_id, reason)
    assert result == country_id
    assert services.access_control.country_blocked_countries == {country_id: reason}

def test_add_country_block_failure():
    # Given
    country_id = "US"
    reason = "Test reason"
    result = services.access_control.add_country_block(country_id, reason)
    assert result == country_id
    assert services.access_control.country_blocked_countries == {country_id: reason}
    # When
    result = services.access_control.add_country_block(country_id, reason)
    # Then
    assert result == country_id
    assert services.access_control.country_blocked_countries == {country_id: reason}

def test_remove_country_block():
    # Given
    country_id = "US"
    reason = "Test reason"
    services.access_control.add_country_block(country_id, reason)
    # When
    services.access_control.remove_country_block(country_id)
    # Then
    assert services.access_control.country_blocked_countries == {}

def test_remove_country_block_failure():
    # Given
    country_id = "US"
    result = services.access_control.remove_country_block(country_id)
    assert result == country_id
    assert services.access_control.country_blocked_countries == {country_id: "Test reason"}
    # When
    result = services.access_control.remove_country_block(country_id)
    # Then
    assert result == country_id
    assert services.access_control.country_blocked_countries == {}
