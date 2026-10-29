import re
from typing import Literal

VersionStatus = Literal["ok", "outdated", "unknown"]


def normalize_version(version: str) -> str:
    """
    strip, lower case and drop leading zeros of every number:
    17.09.04a -> 17.9.4a
    """
    return re.sub(r"\d+", lambda m: str(int(m.group())), version.strip().lower())


def compare_versions(current: str | None, target: str | None) -> VersionStatus:
    """
    unknown if one of both is missing, ok if they are the same, else outdated.
    Only equality counts - the target is the version we want on the device.
    """
    if not current or not target:
        return "unknown"
    if normalize_version(current) == normalize_version(target):
        return "ok"
    return "outdated"
