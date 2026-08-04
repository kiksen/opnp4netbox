import re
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


def parse_service_log(service_log: str) -> dict[str, str]:
    """
    Parses a service log string like:
    PNP-BK-UTIL (2): status=[PnP Running Config Upgrade Service done via backup successfully.], run-by=[pid=618, pname=XEP_wlc, time=18:20:12 UTC Mon Aug 3 2026], src-file-path=[http://192.168.178.70:8000/api/v1/download/config/uuid/183c7e11-bfcf-4ba7-9bfd-0af0031dcb68] (name-len=91), src-backup-path=[/pnp-info/pnp-tmp-config-backup] (backup-size=209), dest-backup-path=[-] (backup-size=0), dest-file-path=[system:/running-config], dst-filesize=[1], expected-filesize=[0], filesize-matched=[No], filesize-failure=[0], get-checksum=[No], verify-checksum=[No], file-checksum=[-], expected-checksum=[-], checksum-matched=[No], checksum-failure=[0], err=0 [PnP Running Config Upgrade Service done via backup successfully.], (elapsed-time=0 sec)"
    If not matches  are found an  emtpy  dict is returned.
    """

    reg = r"([\w+\-]+)\=\[([^\[\]]+)\]"

    all = re.findall(reg, service_log)

    data: dict[str, str] = {}

    for a in all:
        if len(a) == 2:
            data[a[0]] = a[1]

    return data
