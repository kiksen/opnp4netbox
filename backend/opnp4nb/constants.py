import re
from dataclasses import dataclass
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


class FlowStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    FINISHED = "finished"
    FAILED = "failed"
    CANCELLED = "cancelled"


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


class FlowName(StrEnum):
    DEVICEINFO = "DEVICEINFO"
    # Flow for new devices (WORK-REQUEST path A)
    DAY0 = "DAY0"
    IMAGE = "IMAGE"
    NETBOX_CONFIG = "NETBOX_CONFIG"
    DEFAULT_CONFIG = "DEFAULT_CONFIG"
    BACKOFF = "BACKOFF"
    BYE = "BYE"
    EXEC = "EXEC"
    RELOAD = "RELOAD"
    TERMINATE = "TERMINATE"
    TOPOLOGY = "TOPOLOGY"
    WRITE_MEM = "WRITE_MEM"
    WRITE_ERASE = "WRITE_ERASE"
    GET_RUNNING = "GET_RUNNING"
    SH_STACK = "SH_STACK"
    SH_TRUSTPOINTS = "SH_TRUSTPOINTS"
    CERT_INSTALL = "CERT_INSTALL"
    CERT_REMOVE = "CERT_REMOVE"


class FlowGroup(StrEnum):
    """Menu group of a flow. The order of the members is the order in the menu."""

    INFO = "INFO"
    CONFIG = "CONFIG"
    MAINTENANCE = "MAINTENANCE"


@dataclass(frozen=True)
class FlowDef:
    """
    Definition of a flow: its ordered steps and who may start it.

    A frozen dataclass (and not a pydantic model) on purpose: this is fixed
    configuration written in code below (FLOWS), never parsed from user input,
    so it needs no validation/serialization, should be immutable and keeps
    constants.py free of pydantic. The API schema is flow_models.FlowInfo.

    label / description: texts for the UI.
    steps:               works the device runs, in this order.
    min_role:            None -> started by the system only (not by a user, not in
                         the menu). Otherwise the user needs at least this role
                         (see ROLE_HIERARCHY, checked by crud/base.py).
    needs_netbox:        False -> the flow also runs for devices that do not exist in
                         netbox (yet). True -> the device must exist in netbox, the
                         menu disables the flow otherwise.
    group / order:       menu only. Groups are separated by a divider (order of
                         the FlowGroup members), order sorts within a group.
    """

    label: str
    description: str
    steps: tuple[PnpWork, ...]
    min_role: UserRoles | None = None
    group: FlowGroup = FlowGroup.INFO
    order: int = 0
    needs_netbox: bool = True


def _single(
    work: PnpWork,
    label: str,
    min_role: UserRoles | None,
    group: FlowGroup = FlowGroup.INFO,
    order: int = 0,
    description: str | None = None,
    needs_netbox: bool = True,
) -> FlowDef:
    """
    Shortcut for a flow with exactly one step (`steps=(work,)`); the description
    defaults to the label. Flows with several steps are written as FlowDef(...) directly.
    The arguments are the same as the FlowDef fields.
    """
    return FlowDef(
        label=label,
        description=description or label,
        steps=(work,),
        min_role=min_role,
        group=group,
        order=order,
        needs_netbox=needs_netbox,
    )


FLOWS: dict[FlowName, FlowDef] = {
    # DEVICEINFO must be the first step of DAY0: its response handler creates the
    # device in netbox (exists_in_netbox = True), which the following steps need.
    FlowName.DAY0: FlowDef(
        label="Day 0",
        description="Provisioning of a new device",
        steps=(PnpWork.DEVICEINFO, PnpWork.CERT_INSTALL, PnpWork.DEVICE_AUTH),
        needs_netbox=False,
    ),
    # --- INFO ---
    FlowName.DEVICEINFO: _single(
        PnpWork.DEVICEINFO,
        "Get device information",
        UserRoles.Reloader,
        FlowGroup.INFO,
        1,
        description="Device will send its information like hostname, version or IP address and opnp4nb will update its database.",
        needs_netbox=False,
    ),
    FlowName.TOPOLOGY: _single(
        PnpWork.TOPOLOGY,
        "Get device topology",
        UserRoles.Reloader,
        FlowGroup.INFO,
        2,
        description="Your device will pick up a job to send its topology information.",
        needs_netbox=False,
    ),
    FlowName.GET_RUNNING: _single(
        PnpWork.GET_RUNNING,
        "Get running config",
        UserRoles.DefaultConfig,
        FlowGroup.INFO,
        3,
        description="Your device will pick up a job to send its current running configuration.",
    ),
    FlowName.SH_STACK: _single(
        PnpWork.SH_STACK,
        "Show PnP stack info",
        UserRoles.DefaultConfig,
        FlowGroup.INFO,
        4,
        description="Your device will pick up a job to send the output of 'show pnp stack-info'.",
    ),
    FlowName.SH_TRUSTPOINTS: _single(
        PnpWork.SH_TRUSTPOINTS,
        "Show crypto PKI trustpoints",
        UserRoles.DefaultConfig,
        FlowGroup.INFO,
        5,
        description="Your device will pick up a job to send the output of 'show crypto pki trustpoints'.",
    ),
    FlowName.EXEC: _single(
        PnpWork.EXEC,
        "Run show commands",
        UserRoles.DefaultConfig,
        FlowGroup.INFO,
        6,
        description="Your device will pick up a show exec job. The database will be updated after opnp4nb got the result.",
    ),
    # --- CONFIG ---
    FlowName.DEFAULT_CONFIG: FlowDef(
        label="Load default configuration",
        description="Load the default configuration",
        steps=(PnpWork.DEVICE_AUTH, PnpWork.DEFAULT_CONFIG),
        min_role=UserRoles.DefaultConfig,
        group=FlowGroup.CONFIG,
        order=1,
        needs_netbox=False,
    ),
    FlowName.NETBOX_CONFIG: FlowDef(
        label="Load netbox configuration",
        description="Load the configuration rendered from netbox",
        steps=(PnpWork.DEVICE_AUTH, PnpWork.NETBOX_CONFIG),
        min_role=UserRoles.NetboxConfig,
        group=FlowGroup.CONFIG,
        order=2,
    ),
    FlowName.WRITE_MEM: _single(
        PnpWork.WRITE_MEM,
        "Write running config!",
        UserRoles.Reloader,
        FlowGroup.CONFIG,
        3,
        description="Your device will pick up a job to save its running configuration to memory (write memory).",
    ),
    # --- MAINTENANCE ---
    FlowName.IMAGE: FlowDef(
        label="Load image",
        description="Load image and refresh device information",
        steps=(PnpWork.IMAGE, PnpWork.DEVICEINFO),
        min_role=UserRoles.Updater,
        group=FlowGroup.MAINTENANCE,
        order=1,
    ),
    FlowName.RELOAD: _single(
        PnpWork.RELOAD,
        "Reload device",
        UserRoles.Reloader,
        FlowGroup.MAINTENANCE,
        2,
        description="Your device will pick up a reload job.",
        needs_netbox=False,
    ),
    FlowName.WRITE_ERASE: _single(
        PnpWork.WRITE_ERASE,
        "Erase startup config!",
        UserRoles.NetboxConfig,
        FlowGroup.MAINTENANCE,
        3,
        description="Your device will pick up a job to erase its startup configuration (write erase). After the next reload the device starts with an empty configuration!",
        needs_netbox=False,
    ),
    # --- system only (min_role=None) ---
    FlowName.BACKOFF: _single(PnpWork.BACKOFF, "Backoff", None, needs_netbox=False),
    FlowName.BYE: _single(PnpWork.BYE, "Bye", None, needs_netbox=False),
    FlowName.TERMINATE: _single(
        PnpWork.TERMINATE, "Terminate PnP", None, needs_netbox=False
    ),
    FlowName.CERT_INSTALL: _single(
        PnpWork.CERT_INSTALL, "Install certificate", None, needs_netbox=False
    ),
    FlowName.CERT_REMOVE: _single(
        PnpWork.CERT_REMOVE, "Remove certificate", None, needs_netbox=False
    ),
}


class UserType(Enum):
    local = "local"
    entra = "entraId"
