"""Name and size rules for Keep buckets, keys, apps and channels."""

import re


class KeepNameError(ValueError):
    def __init__(self, field, message):
        self.field = field
        super().__init__(message)


NAME_RE = re.compile(r"[a-z0-9][a-z0-9_-]{0,62}")


def check_name(value, field="bucket") -> str:
    if not isinstance(value, str) or NAME_RE.fullmatch(value) is None:
        raise KeepNameError(
            field,
            f"{field} must be 1-63 lowercase letters, digits, '-' or '_', starting with a letter or digit",
        )
    return value


def check_key(value) -> str:
    if not isinstance(value, str) or not 1 <= len(value) <= 512:
        raise KeepNameError("key", "key must be 1-512 characters")
    if value.startswith("/"):
        raise KeepNameError("key", "key must not start with '/'")
    if "\\" in value:
        raise KeepNameError("key", "key must not contain '\\'")
    if any(ord(char) < 32 or ord(char) == 127 for char in value):
        raise KeepNameError("key", "key must not contain control characters")
    if any(segment in ("", ".", "..") for segment in value.split("/")):
        raise KeepNameError("key", "key segments must be non-empty and not '.' or '..'")
    return value


def check_entity_id(value, field="entity_id") -> str:
    if not isinstance(value, str) or not 1 <= len(value) <= 255:
        raise KeepNameError(field, f"{field} must be 1-255 characters")
    if any(ord(char) < 32 or ord(char) == 127 for char in value):
        raise KeepNameError(field, f"{field} must not contain control characters")
    return value


def check_tenant_id(value) -> str:
    if not isinstance(value, str) or re.fullmatch(r"[A-Za-z0-9-]{1,36}", value) is None:
        raise KeepNameError("tenant", "tenant must be 1-36 letters, digits or '-'")
    return value
