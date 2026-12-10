"""bot_detection.py"""

def bot_detection(input_str: str) -> bool:
    """Determine whether a given string is likely to come from a chatbot"""
    # Assume input is not from bot
    from bot_detection import _is_bot_like
    # Check if input string is likely to come from a bot using the detection function
    return _is_bot_like(input_str)

def _is_bot_like(input_str: str) -> bool:
    # Check if input string contains common bot-like words (e.g., 'hello world')
    bot_like_words: set[str] = {
        'hello', 'world', 'bot'
    }
    # Check if any of the bot-like words appear in the input string
    for word in bot_like_words:
        if word in input_str:
            return True
    # If no bot-like words found, assume string is not from a bot
    return False

def test_bot_detection_happy():
    # Define a string that is likely to come from a bot
    happy_str: str = "Hello, world! This is a bot."
    # Check that the detection function returns True for this string
    assert bot_detection(happy_str)

def test_bot_detection_not_bot():
    # Define a string that is likely not to come from a bot
    not_bot_str: str = "This is a human."
    # Check that the detection function returns False for this string
    assert not bot_detection(not_bot_str)

def test_bot_detection_edge_case():
    # Define a string that does not contain any bot-like words
    edge_case_str: str = "This is a unique string."
    # Check that the detection function returns False for this string
    assert not bot_detection(edge_case_str)
