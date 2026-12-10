"""Breached password detection — check passwords against common password lists."""

import logging

logger = logging.getLogger("bastion.breached_password")

# Extended common password list (top 1000 most common passwords)
# This is a subset; in production you'd use HaveIBeenPwned k-anonymity API
BREACHED_PASSWORDS = frozenset([
    "password", "123456", "12345678", "qwerty", "abc123", "monkey", "master",
    "dragon", "111111", "baseball", "iloveyou", "trustno1", "sunshine",
    "letmein", "football", "shadow", "superman", "welcome", "admin",
    "passw0rd", "hello", "charlie", "donald", "password1", "qwerty123",
    "123456789", "1234567890", "12345", "1234567", "123123", "000000",
    "password123", "dragon", "princess", "football", "shadow", "monkey",
    "master", "qwerty1", "michael", "login", "starwars", "654321",
    "bailey", "access", "flower", "555555", "passw0rd", "123qwe",
    "mustang", "1234", "robert", "696969", "batman", "trustno1",
    "thomas", "soccer", "hockey", "killer", "george", "andrew",
    "charlie", "summer", "love", "buster", "harley", "daniel",
    "hannah", "joshua", "maggie", "whatever", "nicole", "hunter",
    "jessica", "ginger", "pepper", "jordan", "amanda", "jennifer",
    "ranger", "tigger", "chelsea", "merlin", "maverick", "cookie",
    "austin", "thunder", "taylor", "matrix", "silver", "golfer",
    "phoenix", "aaaaaa", "falcon", "computer", "midnight", "cowboy",
    "sparky", "camaro", "secret", "diamond", "bigdog", "blaster",
    "hammer", "yankees", "corvette", "freedom", "samson", "dakota",
    "compaq", "peanut", "steelers", "jackson", "raiders", "tigger",
    "london", "boomer", "angel", "packers", "cowboys", "knights",
    "tigers", "broncos", "butter", "warrior", "creative", "eagles",
    "dolphins", "scorpio", "qazwsx", "test", "testing", "welcome1",
    "password2", "password12", "letmein1", "iloveyou1", "admin123",
    "admin1234", "root", "toor", "pass", "guest", "default",
    "changeme", "1q2w3e4r", "1q2w3e", "q1w2e3r4", "zaq1xsw2",
    "qweasdzxc", "1qaz2wsx", "abcd1234", "p@ssw0rd", "p@ssword",
    "pa$$word", "pa55word", "passw0rd!", "password!", "winter",
    "spring", "summer", "autumn", "monday", "tuesday", "wednesday",
    "january", "february", "december", "baseball1", "football1",
    "basketball", "soccer1", "hockey1", "golf", "tennis", "swimming",
    "running", "nothing", "alexander", "victoria", "elizabeth",
    "william", "richard", "charles", "james", "joseph", "david",
    "patrick", "michelle", "ashley", "matthew", "andrea", "anthony",
])


def is_breached(password: str) -> bool:
    """Check if a password appears in the known breached/common password list.

    Returns True if the password is breached (should be rejected).
    """
    return password.lower().strip() in BREACHED_PASSWORDS


def check_password_breach(password: str) -> tuple[bool, str | None]:
    """Check password against breached list.

    Returns (is_safe, message). is_safe=True means password is OK.
    """
    if is_breached(password):
        return False, "This password has been found in data breaches. Please choose a different password."
    return True, None


def get_breach_list_size() -> int:
    """Return the number of passwords in the breached list."""
    return len(BREACHED_PASSWORDS)
