"""Checks shared by the create and update schemas."""

from typing import Any


def ensure_not_blank(value: str, label: str) -> str:
    # The NOT NULL constraints on the lookup names do not stop an empty
    # string, and the services strip whitespace, so "   " would be stored
    # as "".
    if not value.strip():
        raise ValueError(f"{label} must not be empty")
    return value


def ensure_no_blank_items(values: list[str], label: str) -> list[str]:
    # The list itself may be empty; each entry must have a value.
    if any(not value.strip() for value in values):
        raise ValueError(f"{label} must not contain empty values")
    return values


def ensure_strict_int(value: Any) -> Any:
    # Reject "2", 2.0 and True, which pydantic would otherwise coerce.
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError("Must be an integer between 1 and 4")
    return value
