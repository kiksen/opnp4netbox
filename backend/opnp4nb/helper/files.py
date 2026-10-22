import json
import os
import re
import textwrap
from datetime import datetime
from pathlib import Path
from typing import Any, Literal

import xmltodict
from lxml import etree

from ..config import config
from ..helper.logging_config import logger
from ..messages import MSG
from ..models import pydantic_models as P
from .print import print as print
from .udi_parser import parse_udi_or_none

# one dump file per device and server start: XML_PATH/<serial>/<SERVER_START>.xml
SERVER_START = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")

DIRECTION_MARKER = {"receive": "receive <<<-", "send": "->>> send"}


def dump_xml_to_file(
    xml_data: str,
    direction: Literal["receive", "send"],
    label: str = "",
    force: bool = False,
) -> None:
    """
    Appends a pretty printed pnp message to the conversation file of the device
    XML_PATH/<serial>/<SERVER_START>.xml with a receive/send marker
    (received messages indented).

    :param xml_data: raw XML string
    :param direction: "receive" (from the device) or "send" (answer to the device)
    :param label: optional text for the marker line (e.g. WORK-REQUEST)
    :param force: dump even if config.XML_DUMP is false
    """
    if not force:
        if not config.XML_DUMP:
            return

    # broken xml is dumped as it is into "unknown", the dump must never raise
    serial = None
    try:
        root = etree.fromstring(
            xml_data.encode(), etree.XMLParser(remove_blank_text=True)
        )
        # lastResponse repeats the previous answer and bloats the dump
        for last in root.iter("{*}lastResponse"):
            for child in list(last):
                last.remove(child)
            last.text = "removed (lastResponse content omitted in dump)"
        pretty = etree.tostring(
            root, pretty_print=True, xml_declaration=True, encoding="utf-8"
        ).decode()
        serial = parse_udi_or_none(root.get("udi") or "", "serial_number")
    except etree.XMLSyntaxError:
        pretty = xml_data

    directory = config.XML_PATH / re.sub(r"[^A-Za-z0-9_-]", "_", serial or "unknown")
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{SERVER_START}.xml"

    marker = f"==== {datetime.now():%Y-%m-%d %H:%M:%S.%f}"[:-3]
    marker += f"  {DIRECTION_MARKER[direction]}  {label}".rstrip() + " ===="

    logger.info(MSG.FILES.XML_DUMP.format(path=path, filename=""))
    # received messages indented, sent messages not -> easy to tell apart
    body = pretty.rstrip()
    if direction == "receive":
        body = textwrap.indent(body, "    ")

    with open(path, "a", encoding="utf-8") as f:
        f.write(f"{marker}\n{body}\n\n")


def get_log_directory_list(
    directory: Path, suffix: str = ".log", recursive: bool = False
) -> list[P.FileListEntry]:
    """
    input: path with the log file direcotry.
    return: list of filelistEntry Objects
    suffix: one suffix of a filetype e.g. .log or .xml
    recursive: also search subdirectories, filename is then relative (e.g. serial/file.xml)
    """

    directory = directory.resolve()
    print(directory)
    result: list[P.FileListEntry] = []

    files = (
        sorted(directory.rglob(f"*{suffix}"))
        if recursive
        else [directory / f for f in os.listdir(directory)]
    )

    for index, pf in enumerate(files):
        if pf.suffix != suffix or not pf.is_file():
            continue

        dt = pf.stat()
        result.append(
            P.FileListEntry(
                id=index,
                filename=pf.relative_to(directory).as_posix(),
                mdatetime=datetime.fromtimestamp(dt.st_mtime),
                cdatetime=datetime.fromtimestamp(dt.st_ctime),
            )
        )

    return result


def test_file_loader(filename: Path) -> dict[str, Any]:
    with open(filename.resolve()) as f:
        text = f.read()
    if filename.suffix == ".json":
        return json.loads(text)
    elif filename.suffix == ".xml":
        return xmltodict.parse(text)
    raise ValueError(f"Unsupported file extension: {filename.suffix}")
