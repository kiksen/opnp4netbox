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

# Liveness of a device by the age of last_seen, same limits as the frontend
# (frontend/src/components/AppDevices/Devices/liveness.js, DEFAULT_LIMITS).
# This constants are only used for the config/status view
DEVICE_LATE_AFTER_SECONDS: int = 3 * 60
DEVICE_LOST_AFTER_SECONDS: int = 5 * 60

# tolerated clock skew when verifying exp (and nbf) of JWTs
TOKEN_LEEWAY_SECONDS: int = 30


class URN(StrEnum):
    DEVICEINFO = "urn:cisco:pnp:device-info"
    IMAGE = "urn:cisco:pnp:image-install"
    CONFIG = "urn:cisco:pnp:config-upgrade"
    BYE = "urn:cisco:pnp:work-info"
    FAULT = "urn:cisco:pnp:fault"
    INFO = (
        "urn:cisco:pnp:work-info"  # same value as BYE: BYE is an alias of this member
    )

    EXEC = "urn:cisco:pnp:cli-exec"
    CAPABILITY = "urn:cisco:pnp:capability"
    BACKOFF = "urn:cisco:pnp:backoff"
    RELOAD = "urn:cisco:pnp:reload"
    TOPOLOGY = "urn:cisco:pnp:topology"
    DEVICE_SETUP = "urn:cisco:pnp:device-setup"
    TOKEN_AUTH = "urn:cisco:pnp:token-auth"
    DEVICE_AUTH = "urn:cisco:pnp:device-auth"
    CERT_INSTALL = "urn:cisco:pnp:certificate-install"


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
    SHOW_STARTUP = "SHOW_STARTUP"
    SHOW_LOG = "SHOW_LOG"
    SET_STACK_PRIO = "SET_STACK_PRIO"


class FlowStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    FINISHED = "finished"
    FAILED = "failed"
    CANCELLED = "cancelled"
    SKIPPED = "skipped"  # not needed, e.g. the certificate is already installed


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
