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


class PnpPacketType(StrEnum):
    REQUEST = "request"
    RESPONSE = "response"
    INFO = "info"


class PnpWorkStatus(Enum):
    # PAUSE = "not working"
    WAITING = "WAITING"  # waiting to start"
    WORKING = "WORKING"  # device is working"
    # FINISHED = "work finished"


class PnpWork(Enum):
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


# Which work can run even if device.exists_in_netbox == false, since Netbox is not needed for that
PnpWorkWithoutNetbox = (
    PnpWork.DEVICEINFO,
    PnpWork.DEFAULT_CONFIG,
    PnpWork.TERMINATE,
    PnpWork.TOPOLOGY,
)


class UserRoles(Enum):
    Admin = "Admin"
    DefaultConfig = "DefaultConfig"
    NetboxConfig = "NetboxConfig"
    Updater = "Updater"
    Reloader = "Reloader"
    NoPermission = "NoPermission"


ROLE_ADMIN = [UserRoles.Admin]
ROLE_DEFAULT_CONFIG = [UserRoles.Admin, UserRoles.DefaultConfig]
ROLE_NETBOX_CONFIG = [UserRoles.Admin, UserRoles.DefaultConfig, UserRoles.NetboxConfig]
ROLE_UPDATER = [
    UserRoles.Admin,
    UserRoles.DefaultConfig,
    UserRoles.NetboxConfig,
    UserRoles.Updater,
]
ROLE_RELOADER = [
    UserRoles.Admin,
    UserRoles.DefaultConfig,
    UserRoles.NetboxConfig,
    UserRoles.Updater,
    UserRoles.Reloader,
]
ROLE_ALL = [
    UserRoles.Admin,
    UserRoles.DefaultConfig,
    UserRoles.NetboxConfig,
    UserRoles.Updater,
    UserRoles.Reloader,
]


class UserType(Enum):
    local = "local"
    entra = "entraId"
