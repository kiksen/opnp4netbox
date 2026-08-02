from typing import Literal

from ..constants import RE_UDI
from ..exceptions import WrongValueError


def parse_udi(
    udi: str, return_type: Literal["model_type", "hw_version", "serial_number"]
) -> str:
    """
    Returns a valid string or raises an WrongValueError Exception
    """
    match = RE_UDI.match(udi)

    if match:
        if return_type == "model_type":
            return match.group("model_type")
        elif return_type == "hw_version":
            return match.group("hw_version")
        elif return_type == "serial_number":
            return match.group("serial_number")
    else:
        raise WrongValueError(f"Could not parse UDI '{udi}'")


def parse_udi_or_none(
    udi: str, return_type: Literal["model_type", "hw_version", "serial_number"]
) -> str | None:
    """
    Returns a valid string or None if UDI parsing failed
    """
    try:
        return parse_udi(udi, return_type)
    except WrongValueError:
        return None
