"""
import pytest
from pytest import fixture

def test_email_change():
    # Given
    email = 'example@example.com'
    new_email = email + '123'
    expected = 'example@example.com123'

    # When
    result = email_change(email, new_email)

    # Then
    assert result == expected

def test_email_change_edge_case_1():
    # Given
    email = ''
    new_email = 'example@example.com'
    expected = 'example@example.com'

    # When
    result = email_change(email, new_email)

    # Then
    assert result == expected

def test_email_change_edge_case_2():
    # Given
    email = 'example@'
    new_email = ''
    expected = 'example@'  # empty string should be left unchanged

    # When
    result = email_change(email, new_email)

    # Then
    assert result == expected

def test_email_change_edge_case_3():
    # Given
    email = 'example@example.com'
    new_email = ''
    expected = 'example@example.com'  # empty string should be left unchanged

    # When
    result = email_change(email, new_email)

    # Then
    assert result == expected

def test_email_change_edge_case_4():
    # Given
    email = ''
    new_email = ''
    expected = ''

    # When
    result = email_change(email, new_email)

    # Then
    assert result == expected

def test_email_change_edge_case_5():
    # Given
    email = None
    new_email = 'example@example.com'
    expected = 'example@example.com'

    # When
    result = email_change(email, new_email)

    # Then
    assert result == expected

def test_email_change_edge_case_6():
    # Given
    email = 'example'
    new_email = 'example@example.com'
    expected = 'example@example.com'

    # When
    result = email_change(email, new_email)

    # Then
    assert result == expected

def test_email_change_edge_case_7():
    # Given
    email = 'example.com'
    new_email = 'example@example.com'
    expected = 'example.com'

    # When
    result = email_change(email, new_email)

    # Then
    assert result == expected
    """
