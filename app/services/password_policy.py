import re
from dataclasses import dataclass

from utils.security import verify_password

COMMON_PASSWORDS = frozenset([
    "password", "123456", "12345678", "qwerty", "abc123", "monkey", "master",
    "dragon", "111111", "baseball", "iloveyou", "trustno1", "sunshine",
    "letmein", "football", "shadow", "superman", "welcome", "admin",
    "passw0rd", "hello", "charlie", "donald", "password1", "qwerty123",
])


@dataclass
class PasswordPolicy:
    min_length: int = 8
    require_uppercase: bool = True
    require_lowercase: bool = True
    require_digit: bool = True
    require_special: bool = True
    check_common: bool = True
    history_count: int = 5


# Module-level default; override via set_policy() or pass to validate_password()
_policy = PasswordPolicy()


def set_policy(**kwargs) -> PasswordPolicy:
    global _policy
    _policy = PasswordPolicy(**kwargs)
    return _policy


def validate_password(
    password: str,
    user_id: str | None = None,
    password_history: list[str] | None = None,
    policy: PasswordPolicy | None = None,
) -> tuple[bool, list[str]]:
    p = policy or _policy
    errors: list[str] = []

    if len(password) < p.min_length:
        errors.append(f"Must be at least {p.min_length} characters")
    if p.require_uppercase and not re.search(r"[A-Z]", password):
        errors.append("Must contain an uppercase letter")
    if p.require_lowercase and not re.search(r"[a-z]", password):
        errors.append("Must contain a lowercase letter")
    if p.require_digit and not re.search(r"\d", password):
        errors.append("Must contain a digit")
    if p.require_special and not re.search(r"[^A-Za-z0-9]", password):
        errors.append("Must contain a special character")
    if p.check_common and password.lower() in COMMON_PASSWORDS:
        errors.append("Password is too common")

    if password_history and p.history_count > 0:
        recent = password_history[: p.history_count]
        for old_hash in recent:
            if verify_password(password, old_hash):
                errors.append(f"Cannot reuse any of your last {p.history_count} passwords")
                break

    return (len(errors) == 0, errors)
