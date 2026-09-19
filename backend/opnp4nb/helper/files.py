import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any

import xmltodict
from lxml import etree
from pydantic import ValidationError

from .. import constants as C
from ..config import config
from ..exceptions import NotFoundError
from ..helper.logging_config import logger
from ..messages import MSG
from ..models import pnp_models as PNP
from ..models import pydantic_models as P
from .print import print as print


def load_config_file(
    filename: Path, name: str = "Default configuration"
) -> P.DeviceConfig:
    """
    name = Name of the configuration. Just a random string
    filename = path + filename
    Used to load a cisco configuration file from disk
    """
    device_config = P.DeviceConfig(name=name, filename=str(filename))

    try:
        with open(filename, "r") as f:
            buffer = f.readlines()
    except FileNotFoundError:
        raise NotFoundError(MSG.FILES.FILE_NOT_FOUND.format(filename=filename))

    device_config.config = [b.strip() for b in buffer]

    return device_config


def dump_xml_to_file(
    xml_data: str, get: str = "", force: bool = False, verbose: bool = False
) -> None:
    """
    Pretty-printet einen XML-String und schreibt ihn in eine Datei.

    :param xml_string: Rohes XML als String
    :param path: Zieldatei (z.B. "output.xml")
    :param encoding: Zeichenkodierung (default: utf-8)
    """
    if not force:
        if not config.XML_DUMP:
            return

    dict_xml = xmltodict.parse(xml_data)

    if verbose:
        print(dict_xml)

    pnp_data = dict_xml.get("pnp", {})
    if pnp_data.get("response"):
        packet_type = C.PnpPacketType.RESPONSE
    elif pnp_data.get("request"):
        packet_type = C.PnpPacketType.REQUEST
    elif pnp_data.get("info"):
        packet_type = C.PnpPacketType.INFO
    else:
        packet_type = None

    path = config.XML_PATH

    if packet_type == C.PnpPacketType.RESPONSE:
        try:
            response = PNP.PnpEnvelope.model_validate(dict_xml).root
            filename = f"{datetime.now()}-{response.model_type}-{response.response_urn}-response"
        except ValidationError:
            filename = f"{datetime.now()}-response-{get}"
    elif packet_type == C.PnpPacketType.INFO:
        filename = f"{datetime.now()}-info-{get}"
    else:
        filename = f"{datetime.now()}-{get}"

    if filename.lower().endswith(".xml"):
        filename = filename[0:-4]

    filename = filename.replace(".", "_")
    filename = filename.replace(":", "_")
    path = path / f"{filename}.xml"

    logger.info(MSG.FILES.XML_DUMP.format(path=path, filename=""))
    # path = "test.xml"
    root = etree.fromstring(xml_data.encode())
    tree = etree.ElementTree(root)
    tree.write(
        str(path),
        pretty_print=True,
        xml_declaration=True,
        encoding="utf-8",
    )


def get_log_directory_list(
    directory: Path, suffix: str = ".log"
) -> list[P.FileListEntry]:
    """
    input: path with the log file direcotry.
    return: list of filelistEntry Objects
    suffix: one suffix of a filetype e.g. .log or .xml
    """

    directory = directory.resolve()
    print(directory)
    result: list[P.FileListEntry] = []

    for index, f in enumerate(os.listdir(directory)):
        pf = Path(f)
        if pf.suffix != suffix:
            continue

        dt = (directory / pf.name).stat()
        result.append(
            P.FileListEntry(
                id=index,
                filename=pf.name,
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
