from app import commands

def test_retry_exponential_backoff():
    # Happy path: 3 retries, 3 calls to be completed
    def mock_func():
        return "OK"

    def mock_command(cmd):
        return "complete"

    commands.register_command("test", mock_func, 3, 1, 5, 30)
    assert commands.execute_command("test") == "complete"
    assert commands.execute_command("test") == "complete"
    assert commands.execute_command("test") == "complete"

def test_retry_exponential_backoff_fails():
    # Failure path: 3 retries, 1 call completed
    def mock_func():
        raise Exception("Failed")

    def mock_command(cmd):
        return "complete"

    commands.register_command("test", mock_func, 3, 1, 5, 30)
    assert commands.execute_command("test") == "complete"
