import pytest

from app import definitions, testutil

def test_par_flow_success():
    testutil.start_test()

    definitions.start_par_flow(1, 'user')
    definitions.start_browser_flow()

    definitions.assert_par_flow_success()

    testutil.end_test()

def test_par_flow_failure():
    testutil.start_test()

    definitions.start_par_flow(2, 'invalid_user')
    definitions.assert_par_flow_failure()  # this should raise an exception

    testutil.end_test()
