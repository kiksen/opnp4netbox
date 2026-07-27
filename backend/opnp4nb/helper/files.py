import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any

import xmltodict
from lxml import etree
from rich import print as print

from .. import constants as C
from ..config import config
from ..exceptions import NotFoundError
from ..helper.logging_config import logger
from ..messages import MSG
from ..models import pnp_models as pnp
from ..models import pydantic_models as P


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

    data = pnp.WorkBaseData(xml_data)

    # if len(filter) > 0:
    #     if data.packet_type == C.PnpPacketType.RESPONSE:
    #         if

    # if data.response_urn in (
    #     C.URN_DEVICEINFO,
    #     C.URN_EXEC,
    #     C.URN_CONFIG,
    #     C.URN_IMAGE,
    #     C.URN_FAULT,
    #     C.URN_TOPOLOGY,
    # ):

    path = config.XML_PATH

    # print("---->", data.packet_type)
    dict_xml = xmltodict.parse(xml_data)

    if verbose:
        print(dict_xml)

    if data.packet_type == C.PnpPacketType.RESPONSE:
        # need the final model to get response_urn
        data = pnp.WorkResponseData(xml_data)
        filename = f"{datetime.now()}-{data.model_type}-{data.response_urn}-response"

    elif data.packet_type == C.PnpPacketType.INFO:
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


def get_log_directory_list(directory: Path) -> list[P.FileListEntry]:
    """
    input: path with the log file direcotry.
    return: list of filelistEntry Objects
    """

    directory = directory.resolve()
    print(directory)
    result: list[P.FileListEntry] = []

    for index, f in enumerate(os.listdir(directory)):
        pf = Path(f)
        if pf.suffix != ".log":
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
