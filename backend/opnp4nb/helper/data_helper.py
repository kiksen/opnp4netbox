from typing import Any


def _first_or_self(value: dict[str, Any] | list[dict[str, Any]]) -> dict[str, Any]:
    """
    Checks if value is a list an returns the first elment.
    Otherwise it returns value again
    """
    if isinstance(value, list):
        if len(value) > 0:
            return value[0]
    if isinstance(value, dict):
        return value
    return {}


def _ensure_list(
    value: dict[str, Any] | list[dict[str, Any]] | None,
) -> list[dict[str, Any]]:
    """
    Ensures that value is a list!
    If value == None an empty list is returend
    """
    if isinstance(value, list):
        return value
    if value is None:
        return []

    return [value]


def _cut_message(s: str, max_length: int = 255) -> str:
    """Kürzt einen String auf max_length Zeichen und hängt '...' an,
    falls er abgeschnitten wurde."""
    if len(s) <= max_length:
        return s
    return s[: max_length - 3] + "..."
