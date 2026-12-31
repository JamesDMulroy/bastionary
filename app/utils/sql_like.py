"""Escape user text before it goes into a SQL LIKE pattern.

Use with ``column.like(pattern, escape=LIKE_ESCAPE)`` (or ``ilike``) so ``%``
and ``_`` in the input match themselves instead of acting as wildcards.
"""

LIKE_ESCAPE = "\\"


def escape_like(text: str) -> str:
    """Return ``text`` with LIKE wildcards and the escape character escaped."""
    return text.replace("\\", "\\\\").replace("%", r"\%").replace("_", r"\_")
