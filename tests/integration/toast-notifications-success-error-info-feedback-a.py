import pytest

from app.commands import definitions

def test_toast_success():
    definitions.toast('Success message', 'Success type')
    assert definitions.get_last_toast_message() == 'Success message'
    definitions.clear_toast_messages()

def test_toast_failure():
    definitions.toast('Error message', 'Error type')
    assert definitions.get_last_toast_message() == 'Error message'
    definitions.clear_toast_messages()
