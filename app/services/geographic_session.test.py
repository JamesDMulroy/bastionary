from geographic_session import GeographicSession

def test_geographic_session():
    # Happy Path 1
    session = GeographicSession(5)
    assert session.get_session_id() == "5"

    # Happy Path 2
    session = GeographicSession(-1)
    assert session.get_session_id() == "0"

    # Edge Case 1: Invalid input
    import sys
    sys.exit = None  # Replace sys.exit with a fake function that raises a ValueError when called
    assert sys.exit("Invalid input") != "Valid session"

    # Edge Case 2: Non-integer input
    session = GeographicSession(3.14)
    assert session.get_session_id() == "4"
