import re
from enum import Enum, StrEnum

#
# ValueError: Invalid UDI format: PID:IOSv,VID:1.0,SN:9QS5ZME0GDBD2LEETDYXU
# RegEx
# Model-Type:
#  - IOSv, ISR-4451, WS-C3850-24P
# HW_version:
# - V12, V1.0
# Serialnumber:
# all \w+ characters
#

#
# r"PID:(?P<model_type>\w+(?:-\w+)*),VID:(?P<hw_version>[\w\.]+),SN:(?P<serial_number>\w+)"

# VID kann "" sein, also ohne Inhalt.
RE_UDI: re.Pattern[str] = re.compile(
    r"PID:(?P<model_type>\w+(?:-\w+)*),VID:(?P<hw_version>[\w\.]*),SN:(?P<serial_number>\w+)"
)

PNP_SERVICE_USER: str = "pnp-service"

URN_DEVICEINFO: str = "urn:cisco:pnp:device-info"
URN_IMAGE: str = "urn:cisco:pnp:image-install"
URN_CONFIG: str = "urn:cisco:pnp:config-upgrade"
URN_BYE: str = "urn:cisco:pnp:work-info"
URN_FAULT: str = "urn:cisco:pnp:fault"
URN_INFO: str = "urn:cisco:pnp:work-info"
URN_EXEC: str = "urn:cisco:pnp:cli-exec"
URN_CAPABILITY: str = "urn:cisco:pnp:capability"
URN_BACKOFF: str = "urn:cisco:pnp:backoff"
URN_RELOAD: str = "urn:cisco:pnp:reload"
URN_TOPOLOGY: str = "urn:cisco:pnp:topology"
URN_DEVICE_SETUP: str = "urn:cisco:pnp:device-setup"
URN_TOKEN_AUTH: str = "urn:cisco:pnp:token-auth"
URN_DEVICE_AUTH: str = "urn:cisco:pnp:device-auth"
URN_CERT_INSTALL: str = "urn:cisco:pnp:certificate-install"


class PnpPacketType(StrEnum):
    REQUEST = "request"
    RESPONSE = "response"
    INFO = "info"


class PnpWorkStatus(Enum):
    # PAUSE = "not working"
    WAITING = "WAITING"  # waiting to start"
    WORKING = "WORKING"  # device is working"
    # FINISHED = "work finished"


class PnpWork(StrEnum):
    DEVICEINFO = "DEVICEINFO"
    IMAGE = "IMAGE"
    NETBOX_CONFIG = "NETBOX_CONFIG"
    DEFAULT_CONFIG = "DEFAULT_CONFIG"
    BACKOFF = "BACKOFF"
    BYE = "BYE"
    EXEC = "EXEC"
    RELOAD = "RELOAD"
    TERMINATE = "TERMINATE"
    FILETRANSFER = "FILETRANSFER"
    TOPOLOGY = "TOPOLOGY"
    WRITE_MEM = "WRITE_MEM"
    WRITE_ERASE = "WRITE_ERASE"
    GET_RUNNING = "GET_RUNNING"
    TOKEN_AUTH = "TOKEN_AUTH"
    DEVICE_AUTH = "DEVICE_AUTH"
    CERT_INSTALL = "CERT_INSTALL"
    CERT_REMOVE = "CERT_REMOVE"
    SH_STACK = "SH_STACK"
    SH_TRUSTPOINTS = "SH_TRUSTPOINTS"


class FlowStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    FINISHED = "finished"
    FAILED = "failed"
    CANCELLED = "cancelled"


class Flow(Enum):
    DEVICEINFO = [PnpWork.DEVICEINFO]
    # Flow for new devices (WORK-REQUEST path A). Must start with DEVICEINFO:
    # its response handler creates the device in netbox (exists_in_netbox = True),
    # which the following steps need.
    DAY0 = [PnpWork.DEVICEINFO, PnpWork.CERT_INSTALL, PnpWork.DEVICE_AUTH]
    IMAGE = [PnpWork.IMAGE, PnpWork.DEVICEINFO]
    NETBOX_CONFIG = [PnpWork.DEVICE_AUTH, PnpWork.NETBOX_CONFIG]
    DEFAULT_CONFIG = [PnpWork.DEVICE_AUTH, PnpWork.DEFAULT_CONFIG]
    BACKOFF = [PnpWork.BACKOFF]
    BYE = [PnpWork.BYE]
    RELOAD = [PnpWork.RELOAD]
    TERMINATE = [PnpWork.TERMINATE]
    TOPOLOGY = [PnpWork.TOPOLOGY]
    WRITE_MEM = [PnpWork.WRITE_MEM]
    WRITE_ERASE = [PnpWork.WRITE_ERASE]
    GET_RUNNING = [PnpWork.GET_RUNNING]
    SH_STACK = [PnpWork.SH_STACK]
    SH_TRUSTPOINTS = [PnpWork.SH_TRUSTPOINTS]
    CERT_INSTALL = [PnpWork.CERT_INSTALL]
    CERT_REMOVE = [PnpWork.CERT_REMOVE]


# Which work can run even if device.exists_in_netbox == false, since Netbox is not needed for that
PnpWorkWithoutNetbox = (
    PnpWork.DEVICEINFO,
    PnpWork.DEFAULT_CONFIG,
    PnpWork.TERMINATE,
    PnpWork.TOPOLOGY,
    PnpWork.WRITE_ERASE,
    PnpWork.RELOAD,
    PnpWork.CERT_INSTALL,
    PnpWork.CERT_REMOVE,
)


class UserRoles(Enum):
    Admin = "Admin"
    DefaultConfig = "DefaultConfig"
    NetboxConfig = "NetboxConfig"
    Updater = "Updater"
    Reloader = "Reloader"
    NoPermission = "NoPermission"


# Privilege ranking used by require_role(), highest first. A user whose role
# appears at or before the requested minimum_required_role is allowed access.
# NoPermission is intentionally excluded - it is never a valid minimum role.
ROLE_HIERARCHY: list[UserRoles] = [
    UserRoles.Admin,
    UserRoles.NetboxConfig,
    UserRoles.DefaultConfig,
    UserRoles.Updater,
    UserRoles.Reloader,
]


class UserType(Enum):
    local = "local"
    entra = "entraId"
