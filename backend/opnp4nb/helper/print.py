from typing import Any

from rich import print as rich_print
from rich.errors import MarkupError
from rich.markup import escape
from rich.text import Text


def _escape_if_needed(obj: Any) -> Any:
    """
    Escape a string when rich can't render it as markup - other types pass through.
    """

    if type(obj) is str:
        try:
            Text.from_markup(obj)
        except MarkupError:
            # escape string if it can't be rendered.
            return escape(obj)

    return obj


def print(*objects: Any, **kwargs: Any) -> None:
    """
    Some messages comming from the  pnp device contain lots of [] which are used for rich as markdown.
    This function is used during develpment to print nicely a dict/json structure or other strings.

    Takes the same arguments as the builtin print (sep, end, file, flush) so it can
    shadow it without breaking multi argument calls.

    s = "Device(Hostname=switch, site=<site(3) gulli>, ip=192.168.178.66 - BYE|PnpWorkStatus.WAITING [Config upgrade was successfull!\
    (Service log: % % Duplicate permit statement ignored. \
    PNP-BK-UTIL (1): status=[PnP Running Config Upgrade Service done via backup successfully.], run-by=[pid=425, pname=XEP_test,\
    time=20:59:04 UTC Fri Sep 18 2026], src-file-path=[http://192.168.178.70:8000/api/v1/download/default/28222f73-324e-43d9-b8ec-42b4efaf8c26]
    (name-len=87), src-backup-path=[/pnp-info/pnp-tmp-config-backup] (backup-size=168), dest-backup-path=[-] (backup-size=0),
    dest-file-path=[system:/running-config], dst-filesize=[1], expected-filesize=[0], filesize-matched=[No], filesize-failure=[0],
    get-checksum=[No], verify-checksum=[No], file-checksum=[-], expected-checksum=[-], checksum-matched=[No], checksum-failure=[0],
    err=0 [PnP Running Config Upgrade Service done via backup successfully.], (elapsed-time=0 sec))])"
    """

    rich_print(*(_escape_if_needed(obj) for obj in objects), **kwargs)
