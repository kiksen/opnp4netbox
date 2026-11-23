from dataclasses import dataclass
from enum import StrEnum

from pydantic import BaseModel

from .. import constants as C
from .work_parameter_models import WorkParameters


class FlowName(StrEnum):
    DEVICEINFO = "DEVICEINFO"
    # Flow for new devices (WORK-REQUEST path A)
    DAY0 = "DAY0"
    IMAGE = "IMAGE"
    NETBOX_CONFIG = "NETBOX_CONFIG"
    DEFAULT_CONFIG = "DEFAULT_CONFIG"
    BACKOFF = "BACKOFF"
    BYE = "BYE"
    RELOAD = "RELOAD"
    TERMINATE = "TERMINATE"
    TOPOLOGY = "TOPOLOGY"
    WRITE_MEM = "WRITE_MEM"
    WRITE_ERASE = "WRITE_ERASE"
    GET_RUNNING = "GET_RUNNING"
    SH_STACK = "SH_STACK"
    SH_TRUSTPOINTS = "SH_TRUSTPOINTS"
    SHOW_STARTUP = "SHOW_STARTUP"
    SHOW_LOG = "SHOW_LOG"
    STACK_PRIO = "STACK_PRIO"
    INSTALL_REMOVE_INACTIVE = "INSTALL_REMOVE_INACTIVE"
    CERT_INSTALL = "CERT_INSTALL"
    CERT_REMOVE = "CERT_REMOVE"


class FlowGroup(StrEnum):
    """Menu group of a flow. The order of the members is the order in the menu."""

    IMAGE = "IMAGE"
    FACTS = "FACTS"
    CONFIG = "CONFIG"
    DEVICE = "DEVICE"


class BaseModelConfig(BaseModel):
    """
    Base Class to have a global plase to configure the pydantic classes
    """

    model_config = {"from_attributes": True, "populate_by_name": True}


class FlowInfo(BaseModelConfig):
    """
    A flow a user may start (GET /flows). Used to build the menu in the UI.
    """

    name: FlowName
    label: str
    description: str
    group: FlowGroup
    steps: list[C.PnpWork]
    needs_netbox: bool  # False if the flow also runs for devices not in netbox
    needs_stack: bool = False  # True -> the menu hides the flow for non-stack devices


class StackPrioChangeInfo(BaseModelConfig):
    switch: int
    current: int  # priority on the stack (as last reported by the device)
    target: int  # priority in the virtual chassis in netbox
    command: str  # cli command that will be sent


class StackPrioPreview(BaseModelConfig):
    """
    Expected result of the flow STACK_PRIO (GET /device/{id}/flow/STACK_PRIO/preview).
    Based on the last device information, the real plan is made when the flow runs.
    """

    changes: list[StackPrioChangeInfo]
    problem: str = ""  # set -> the flow would change nothing


class FlowBulkRequest(BaseModelConfig):
    """
    Body of PATCH /device/bulk/flow: start one flow on several devices.
    """

    flow: FlowName
    ids: list[int]
    parameters: list[WorkParameters] | None = None


class FlowEntry(BaseModelConfig):
    """
    API-Schema eines Flow-Schritts (ORM: database_models.FlowEntry)
    """

    id: int
    position: int
    work: C.PnpWork
    status: C.FlowStatus
    parameters: None | WorkParameters = None


class FlowRun(BaseModelConfig):
    """
    API-Schema eines Flows (ORM: database_models.FlowRun).

    Die Logik (current, start_next, ...) lebt im ORM-Modell. `status` wird dort
    aus den Einträgen berechnet und hier nur gelesen.
    """

    id: int
    name: str  # z. B. "DAY0"
    status: C.FlowStatus
    entries: list[FlowEntry]


@dataclass(frozen=True)
class FlowDef:
    """
    Definition of a flow: its ordered steps and who may start it.

    A frozen dataclass (and not a pydantic model) on purpose: this is fixed
    configuration written in code below (FLOWS), never parsed from user input,
    so it needs no validation/serialization and should be immutable.
    The API schema is FlowInfo.

    label/description:  texts for the UI.
    steps:              works the device runs, in this order.
    min_role:           None -> started by the system only (not by a user, not in
                        the menu). Otherwise the user needs at least this role
                        (see C.ROLE_HIERARCHY, checked by crud/base.py).
    needs_netbox:       False -> the flow also runs for devices that do not exist in
                        netbox (yet). True -> the device must exist in netbox, the
                        menu disables the flow otherwise.
    needs_stack:        True -> the flow only makes sense for a stack, the menu hides
                        it for devices that are no stack.
    group / order:      menu only. Groups are separated by a divider (order of
                        the FlowGroup members), order sorts within a group.
    """

    label: str
    description: str
    steps: tuple[C.PnpWork, ...]
    min_role: C.UserRoles | None = None
    group: FlowGroup = FlowGroup.DEVICE
    order: int = 0
    needs_netbox: bool = True
    needs_stack: bool = False


FLOWS: dict[FlowName, FlowDef] = {
    # DEVICEINFO must be the first step of DAY0: its response handler creates the
    # device in netbox (exists_in_netbox = True), which the following steps need.
    FlowName.DAY0: FlowDef(
        label="Day 0",
        description="Provisioning of a new device",
        steps=(
            C.PnpWork.DEVICEINFO,
            C.PnpWork.SH_TRUSTPOINTS,
            C.PnpWork.CERT_INSTALL,
            C.PnpWork.DEVICE_AUTH,
            C.PnpWork.DEVICEINFO,
            C.PnpWork.TOPOLOGY,
            C.PnpWork.SHOW_STARTUP,
        ),
        needs_netbox=False,
        min_role=None,
    ),
    FlowName.SH_STACK: FlowDef(
        label="Show PnP stack info",
        description="Your device will pick up a job to send the output of 'show pnp stack-info'.",
        steps=(C.PnpWork.SH_STACK,),
        min_role=None,
    ),
    FlowName.SH_TRUSTPOINTS: FlowDef(
        label="Show crypto PKI trustpoints",
        description="Your device will pick up a job to send the output of 'show crypto pki trustpoints'.",
        steps=(C.PnpWork.SH_TRUSTPOINTS,),
        min_role=None,
    ),
    FlowName.SHOW_STARTUP: FlowDef(
        label="Show startup-config",
        description="Your device will pick up a job to send the output of 'show startup-config'.",
        steps=(C.PnpWork.SHOW_STARTUP,),
        min_role=None,
    ),
    FlowName.BACKOFF: FlowDef(
        label="Backoff",
        description="Backoff",
        steps=(C.PnpWork.BACKOFF,),
        min_role=None,
        needs_netbox=False,
    ),
    FlowName.BYE: FlowDef(
        label="Bye",
        description="Bye",
        steps=(C.PnpWork.BYE,),
        min_role=None,
        needs_netbox=False,
    ),
    FlowName.TERMINATE: FlowDef(
        label="Terminate PnP",
        description="Terminate PnP",
        steps=(C.PnpWork.TERMINATE,),
        min_role=None,
        needs_netbox=False,
    ),
    FlowName.CERT_INSTALL: FlowDef(
        label="Install certificate",
        description="Install certificate",
        steps=(C.PnpWork.CERT_INSTALL,),
        min_role=None,
        needs_netbox=False,
    ),
    FlowName.CERT_REMOVE: FlowDef(
        label="Remove certificate",
        description="Remove certificate",
        steps=(C.PnpWork.CERT_REMOVE,),
        min_role=None,
        needs_netbox=False,
    ),
    # --- MAINTENANCE ---
    FlowName.IMAGE: FlowDef(
        label="Upgrade firmware",
        description="Load image and refresh device information",
        steps=(C.PnpWork.DEVICE_AUTH, C.PnpWork.IMAGE, C.PnpWork.DEVICEINFO),
        min_role=C.UserRoles.Updater,
        group=FlowGroup.IMAGE,
        order=1,
    ),
    FlowName.INSTALL_REMOVE_INACTIVE: FlowDef(
        label="Remove inactive software",
        description="Delete the inactive packages of the device ('install remove inactive'). The files are removed for good.",
        steps=(C.PnpWork.INSTALL_REMOVE_INACTIVE,),
        min_role=C.UserRoles.Updater,
        group=FlowGroup.IMAGE,
        order=2,
        needs_netbox=False,
    ),
    # --- FACTS ---
    FlowName.DEVICEINFO: FlowDef(
        label="Get device information",
        description="Device will send its information like hostname, version or IP address and opnp4nb will update its database.",
        steps=(C.PnpWork.DEVICEINFO,),
        min_role=C.UserRoles.Reloader,
        group=FlowGroup.FACTS,
        order=1,
        needs_netbox=False,
    ),
    FlowName.TOPOLOGY: FlowDef(
        label="Get device topology",
        description="Your device will pick up a job to send its topology information.",
        steps=(C.PnpWork.TOPOLOGY,),
        min_role=C.UserRoles.Reloader,
        group=FlowGroup.FACTS,
        order=2,
        needs_netbox=False,
    ),
    FlowName.GET_RUNNING: FlowDef(
        label="Get running config",
        description="Your device will pick up a job to send its current running configuration.",
        steps=(C.PnpWork.GET_RUNNING,),
        min_role=C.UserRoles.DefaultConfig,
        group=FlowGroup.FACTS,
        order=3,
    ),
    FlowName.SHOW_LOG: FlowDef(
        label="Show logging",
        description="Your device will pick up a job to send the output of 'show logging last 75'.",
        steps=(C.PnpWork.SHOW_LOG,),
        min_role=C.UserRoles.Reloader,
        group=FlowGroup.FACTS,
        order=4,
        needs_netbox=False,
    ),
    # --- CONFIG ---
    FlowName.NETBOX_CONFIG: FlowDef(
        label="Apply NetBox config",
        description="Load the configuration rendered from netbox",
        steps=(C.PnpWork.DEVICE_AUTH, C.PnpWork.NETBOX_CONFIG),
        min_role=C.UserRoles.NetboxConfig,
        group=FlowGroup.CONFIG,
        order=1,
        needs_netbox=True,
    ),
    FlowName.DEFAULT_CONFIG: FlowDef(
        label="Apply config…",
        description="Load the default configuration",
        steps=(C.PnpWork.DEVICE_AUTH, C.PnpWork.DEFAULT_CONFIG),
        min_role=C.UserRoles.DefaultConfig,
        group=FlowGroup.CONFIG,
        order=2,
        needs_netbox=False,
    ),
    FlowName.WRITE_MEM: FlowDef(
        label="Save running config",
        description="Your device will pick up a job to save its running configuration to memory (write memory).",
        steps=(C.PnpWork.WRITE_MEM,),
        min_role=C.UserRoles.Reloader,
        group=FlowGroup.CONFIG,
        order=3,
        needs_netbox=False,
    ),
    # DEVICEINFO first: its response handler compares the stack with the virtual chassis
    # in netbox and appends the needed SET_STACK_PRIO steps
    FlowName.STACK_PRIO: FlowDef(
        label="Set stack priority",
        description="Set the stack priorities of your device to the values of the virtual chassis in netbox.",
        steps=(C.PnpWork.DEVICEINFO,),
        min_role=C.UserRoles.DefaultConfig,
        group=FlowGroup.CONFIG,
        order=4,
        needs_stack=True,
    ),
    # --- DEVICE ---
    FlowName.RELOAD: FlowDef(
        label="Reload device",
        description="Your device will pick up a reload job.",
        steps=(C.PnpWork.RELOAD,),
        min_role=C.UserRoles.Reloader,
        group=FlowGroup.DEVICE,
        order=1,
        needs_netbox=False,
    ),
    FlowName.WRITE_ERASE: FlowDef(
        label="Erase startup config",
        description="Your device will pick up a job to erase its startup configuration (write erase). After the next reload the device starts with an empty configuration!",
        steps=(C.PnpWork.WRITE_ERASE,),
        min_role=C.UserRoles.NetboxConfig,
        group=FlowGroup.DEVICE,
        order=2,
        needs_netbox=False,
    ),
    # --- system only (min_role=None) ---
}
