# from ..config import config
# import enum
# import json
# import re
# import uuid
from dataclasses import dataclass
from typing import Any

import jmespath
import xmltodict
from fastapi import Request
from rich import print as print

from .. import constants as C
from ..messages import MSG
from ..models.pydantic_models import PnpErrorInfo, PnpTopologyElement
from ..pnp.builders import build_error_info, build_topology
from ..pnp.udi_parser import parse_udi
from . import database_models as D


# @dataclass
# class WorkBaseData:
#     data: dict[str, Any]
#     udi: str
#     serial_number: str
#     model_type: str
#     ip_address: str
#     correlator: str
#     packet_type: C.PnpPacketType | None

#     def __init__(self, xml_str: str):

#         self.data = xmltodict.parse(xml_str)
#         self.udi = jmespath.search('pnp."@udi"', self.data)

#         if not self.udi:
#             raise ValueError(MSG.MODELS.UDI_MISSING)

#         self.serial_number = parse_udi(self.udi, "serial_number")
#         self.model_type = parse_udi(self.udi, "model_type")

#         self.ip_address = "0.0.0.0"

#         self.correlator = ""

#         if jmespath.search("pnp.response", self.data):
#             self.packet_type = C.PnpPacketType.RESPONSE

#         elif jmespath.search("pnp.request", self.data):
#             self.packet_type = C.PnpPacketType.REQUEST

#         elif jmespath.search("pnp.info", self.data):
#             self.packet_type = C.PnpPacketType.INFO

#         else:
#             self.packet_type = None

#     def set_ip_address(self, request: Request):
#         """
#         sets an ip address. Gets information from request.

#         :param self: Description
#         :param request: Description
#         :type request: Request
#         """
#         if hasattr(request.client, "host"):
#             self.ip_address = request.client.host

#     @property
#     def get_pnp_info(self) -> dict[str, Any]:
#         """
#         Returns correlator and uid of the device
#         {"data": {"correlator": xxxxx, "udi": yyyyy}}
#         """
#         return {"correlator": self.correlator, "udi": self.udi}


# @dataclass
# class WorkResponseData(WorkBaseData):
#     stack_info: dict[str, Any]
#     stack_list: list[dict[str, Any]]
#     pnp_topology: list[PnpTopologyElement]
#     pnp_error_info: PnpErrorInfo | None

#     software_version: str = ""
#     image_file: str = ""
#     pnp_profile_name: str = ""
#     primary_chassis_udi: str = ""

#     hostname: str = ""
#     response_urn: str = ""
#     # response_result: str = ""

#     # errorStr: str = ""
#     # error: bool = False

#     faultStr: str = ""
#     fault: bool = False

#     # wird bei Config Fehlern mit der Meldung der Cisco CLI gefüllt
#     service_log: str = ""
#     success: bool = False

#     # exec cdp answer
#     cdp: str = ""
#     exec_send: str = ""

#     # stackable: bool

#     def __init__(self, xml_str: str):
#         super().__init__(xml_str)

#         # mutable fields initialisieren - geht nicht als Klassenattribut
#         self.stack_info: dict[str, Any] = {}
#         self.stack_list: list[dict[str, Any]] = []

#         self.correlator = jmespath.search('pnp.response."@correlator"', self.data)
#         self.response_urn = jmespath.search('pnp.response."@xmlns"', self.data)
#         self.success_result = jmespath.search('pnp.response."@success"', self.data)

#         self.success = False
#         if self.success_result == "1":
#             self.success = True

#         # Fault Message
#         if jmespath.search("pnp.response.fault.faultstring", self.data):
#             self.fault = True
#             self.faultStr = jmespath.search("pnp.response.fault.faultstring", self.data)
#             # self.response_result = self.faultStr

#         self.pnp_error_info = build_error_info(self.data)

#         # self.error = True
#         # self.errorStr = jmespath.search(
#         #     "pnp.response.errorInfo.errorMessage", self.data
#         # )
#         # self.response_result = self.errorStr

#         self.pnp_topology: list[PnpTopologyElement] = []

#         self.service_log = jmespath.search("pnp.response.serviceLog", self.data)
#         if not self.service_log:
#             self.service_log = ""

#         #   <response xmlns="urn:cisco:pnp:cli-exec" correlator="CiscoPnP-1.0-R22.80719-I129417-P407-T1727044780-1838" success="1">
#         #     <execLog>
#         #       <dialogueLog>
#         #         <sent>show cdp neighbors detail</sent>
#         #         <received>
#         #           <text>

#         if self.response_urn == C.URN_EXEC:
#             self.exec_send = jmespath.search(
#                 "pnp.response.execLog.dialogueLog.sent", self.data
#             )

#             self.cdp = jmespath.search(
#                 "pnp.response.execLog.dialogueLog.received.text", self.data
#             )
#             print(MSG.MODELS.CDP_DEBUG.format(cdp=self.cdp))
#         #
#         # Topology information - always return a list, event  if  it is emtpy!
#         #
#         if self.response_urn == C.URN_TOPOLOGY:
#             pass
#             self.pnp_topology = build_topology(self.data)
#         #
#         # URN_DEVICE info found!
#         #
#         if self.response_urn == C.URN_DEVICEINFO:
#             self.software_version = jmespath.search(
#                 "pnp.response.imageInfo.versionString", self.data
#             )

#             self.image_file = jmespath.search(
#                 "pnp.response.imageInfo.imageFile", self.data
#             )
#             if self.image_file:
#                 image = self.image_file.split("/")
#                 self.image_file = image[-1]

#             self.pnp_profile_name = jmespath.search(
#                 "pnp.response.thisProfileName", self.data
#             )

#             # thisProfileName not found. IOS-XE seems to have it, IOS not.
#             #
#             if not self.pnp_profile_name:
#                 profile = jmespath.search("pnp.response.profileInfo.profile", self.data)
#                 # profile can be a list or an object
#                 if isinstance(profile, list):
#                     # take first entry
#                     self.pnp_profile_name = jmespath.search(
#                         '"@profile-name"', profile[0]
#                     )

#                 else:
#                     self.pnp_profile_name = jmespath.search(
#                         'pnp.response.profileInfo.profile."@profile-name"', self.data
#                     )

#             self.primary_chassis_udi = jmespath.search(
#                 'pnp.response.udi."primary-chassis"', self.data
#             )

#             self.hostname = jmespath.search(
#                 "pnp.response.hardwareInfo.hostname", self.data
#             )

#             self.stack_info = jmespath.search("pnp.response.stackInfo", self.data)
#             self.stack_list = jmespath.search("pnp.response.stackInfo.stack", self.data)

#             # stack_list von wird von pnp als liste >0 oder als single device zurückgegeben (wenn kein Stack, daher  prüfen ob es eine liste ist)
#             # weiter Funktionen erwarten immer eine Liste, daher diese sicherstellen
#             if self.stack_list is not None and len(self.stack_list) > 0:
#                 for member in self.stack_list:
#                     member["device_type"] = parse_udi(member["udi"], "model_type")
#                     member["serial"] = parse_udi(member["udi"], "serial_number")
#                     member["name"] = self.hostname

#             else:
#                 self.stack_list = [
#                     {
#                         "serial": self.serial_number,
#                         "device_type": self.model_type,
#                         "name": self.hostname,
#                     }
#                 ]
#                 self.primary_chassis_udi = self.udi
#                 # "stackedCount": "2",
#                 # "stack": [
#                 #     {
#                 #         "slot": "1",
#                 #         "role": "Active",
#                 #         "udi": "PID:C9200L-48P-4G,VID:C0,SN:FVHxxxxx",
#                 #         "mode": "INSTALLED",
#                 #          "priority": "10",
#                 #         "macAddress": "4880.0260.0180",
#                 #         "lastReloadReason": "Power Failure or Unknown"
#                 #     },
#                 #     {
#                 #         "slot": "2",
#                 #         "role": "Standby",
#                 #         "udi": "PID:C9200L-48P-4G,VID:C0,SN:FVHxxxxx",
#                 #         "mode": "INSTALLED",
#                 #         "priority": "5",
#                 #         "macAddress": "4880.0260.0b80",
#                 #         "lastReloadReason": "Power Failure or Unknown"
#                 #     }
#                 # ]
#             pass

#     @property
#     def response_result(self) -> str:
#         """
#         Returns success or an error message
#         """
#         service = f"(Service log: {self.service_log})" if self.service_log else ""

#         if self.success:
#             if self.response_urn == C.URN_CONFIG:
#                 return MSG.PNP.CONFIG_UPGRADE_SUCCESS.format(message=service)

#             return f"success{service}"
#         else:
#             if self.pnp_error_info:
#                 return f"{self.pnp_error_info.errorMessage}{service}"
#         return "error"


# @dataclass
# class WorkRequestData(WorkBaseData):
#     hostname: str

#     def __init__(self, xml_str: str):
#         super().__init__(xml_str)

#         self.correlator = jmespath.search('pnp.info."@correlator"', self.data)
#         self.hostname = jmespath.search("pnp.info.deviceId.hostname", self.data)

#     def create_device(self) -> D.Device:
#         device = D.Device()
#         device.udi = self.udi
#         device.serial_number = self.serial_number
#         device.model_type = self.model_type
#         device.ip_address = self.ip_address
#         device.correlator = self.correlator
#         device.work = C.PnpWork.BACKOFF
#         device.work_status = C.PnpWorkStatus.WAITING
#         if self.hostname:
#             device.hostname = self.hostname

#         return device

#     def __str__(self):
#         return f"{self.hostname} ({self.model_type}) / {self.udi} / {self.correlator}"
