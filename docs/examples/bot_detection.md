from bot_detection import detect_bot

def detect_bot_with_threshold(input_str, threshold=0.7):
    """
    Detects if a given input string is likely a bot with a threshold-based approach.

    Args:
        input_str (str): The input string to check.
        threshold (float): The minimum probability threshold for bot detection (default=0.7).

    Returns:
        bool: Whether the input string is likely a bot.
    """
    return detect_bot(input_str) > threshold

input_str = "I love generating automated responses."
is_bot = detect_bot_with_threshold(input_str, 0.6)
if is_bot:
    print("This is a bot!")
else:
    print("This is a human.")
