from datetime import datetime
from typing import Annotated, Any, List, Literal, Optional
from uuid import UUID

from pydantic import (
    UUID4,
    BaseModel,
    Field,
    field_validator,
)
from pydantic.types import StringConstraints

from .. import constants as C


class Standard(BaseModel):
    """
    This class is a standard return for many functions to have a standard way.
    """

    message: str
    status: Literal["0", "1"]
    result: dict[str, Any] | None = None


class DetailReturn(BaseModel):
    """
    Detail is needed because the standard FastAPI return json has a "detail" key.
    """

    detail: Standard


def return_message(
    message: str = "Success",
    status: Literal["0", "1"] = "0",
    result: dict[str, Any] | None = None,
) -> DetailReturn:
    """
    Builds a Detail Return model for good readability.
    """
    return DetailReturn(detail=Standard(message=message, status=status, result=result))


class DeviceConfig(BaseModel):
    """
    Contains a Cisco config file line by line.
    """

    # name of configuration
    name: str

    # Filename and path
    filename: str

    config: list[str] = []


class BaseModelConfig(BaseModel):
    """
    Base Class to have a global plase to configure the pydantic classes
    """

    model_config = {"from_attributes": True, "populate_by_name": True}


class Site(BaseModelConfig):
    id: int
    slug: str
    name: Optional[str] = None
    display: Optional[str] = None
    description: Optional[str] = None

    # Geräte: falls du später DeviceModel hast → hier ersetzen
    # devices: List[Any] = []


class Device(BaseModelConfig):
    id: int
    udi: str
    correlator: str | None

    uuid: UUID4

    hostname: str
    ip_address: str
    serial_number: str
    model_type: str

    site_id: int | None
    site: Site | None

    exists_in_netbox: bool
    first_seen: datetime
    last_seen: datetime

    software_version: str | None
    pnp_profile_name: str | None
    auth_required: bool = False

    work: C.PnpWork
    work_status: C.PnpWorkStatus
    work_parameters: dict[str, Any] | None = None
    last_work_response_urn: str | None
    last_work_response_str: str | None

    topology: list[dict[str, Any]] | None


class Work(BaseModelConfig):
    id: int
    work: C.PnpWork
    description: str


class Role(BaseModelConfig):
    id: int
    role: C.UserRoles
    description: str
    works: List[Work] = []


class LoginUser(BaseModel):
    preferred_username: str
    password_clear: Annotated[
        str, StringConstraints(min_length=4, strip_whitespace=True)
    ]


class ResetPassword(BaseModelConfig):
    password_clear: Annotated[
        str, StringConstraints(min_length=4, strip_whitespace=True)
    ]


class NewUser(LoginUser):
    name: str
    role: C.UserRoles
    sites: list[str] = []


class User(BaseModelConfig):
    id: int
    oid: UUID
    name: str
    preferred_username: str
    user_type: C.UserType
    role: Role | None

    include_tags: str | None
    exclude_tags: str | None

    first_seen: datetime = Field(default_factory=datetime.now)
    last_seen: datetime = Field(default_factory=datetime.now)

    sites: List[Site] = []


class UserFull(User):
    password_hash: str | None


class LoginToken(BaseModel):
    token: str


class DeviceLog(BaseModelConfig):
    id: int
    timestamp: datetime
    device_id: int
    preferred_username: str | None
    level: str | None
    message: str | None


class SystemLog(BaseModelConfig):
    id: int
    timestamp: datetime
    preferred_username: str | None = Field(default="")
    message: str | None = Field(default="")
    data: dict[str, Any] | None


class ExecResult(BaseModelConfig):
    id: int
    timestamp: datetime
    device_id: int
    exec_send: str
    received_text: list[str]

    @field_validator("received_text", mode="before")
    @classmethod
    def split_received_text(cls, v: str | list[str] | None) -> list[str]:
        if v is None:
            return []
        if isinstance(v, list):
            return v
        return v.splitlines()


class ConfigFile(BaseModelConfig):
    """
    Read model for the standalone cisco config files (table "config").

    content is a plain str - not a list[str] like ExecResult.received_text or
    DeviceConfig.config. Those two are read-only artifacts which are printed
    line by line, this one is a round-trip value: the editor sends it back
    unchanged and splitlines()/join() would eat a trailing newline, so a saved
    file would never compare equal to what was sent.
    """

    id: int
    name: str
    description: str | None = None
    content: str = ""
    is_default: bool = False
    created: datetime
    updated: datetime


class NewConfigFile(BaseModel):
    """
    Body of POST /config
    """

    name: Annotated[
        str, StringConstraints(min_length=1, max_length=75, strip_whitespace=True)
    ]
    description: Annotated[str, StringConstraints(max_length=255)] | None = None
    content: str = ""


class UpdateConfigFile(BaseModel):
    """
    Body of PUT /config/{id} - the editor always sends the whole resource back,
    so this is a full replacement and name is required.
    """

    name: Annotated[
        str, StringConstraints(min_length=1, max_length=75, strip_whitespace=True)
    ]
    description: Annotated[str, StringConstraints(max_length=255)] | None = None
    content: str = ""
    is_default: bool = False


class ConfigJson(BaseModel):
    """
    Docstring for ConfigJson:
    Downloaded by main.html to configure the client.
    """

    entra_tenant: str
    entra_app_id: str
    redirect_url: str  # where you are redirected after you login
    api_url: str


class FileListEntry(BaseModel):
    id: int
    filename: str
    mdatetime: datetime  # modified
    cdatetime: datetime  # created


class DeviceType(BaseModelConfig):
    device_type: str
    # netbox custom field to find the firmeware_filename -> on a netbox modeltype
    firmware_custom_field: str
    firmware_filename: str | None = ""
    # ios or ios-xe
    platform: str | None = ""
    flash: str | None = ""
    error: str | None = ""
    image_server: str | None = ""


class WorkDeviceInfoParameter(BaseModelConfig):
    """
    Parameters needed for device-info work
    """

    work: Literal[C.PnpWork.DEVICEINFO] = C.PnpWork.DEVICEINFO


class WorkImageParameter(BaseModelConfig):
    """
    Parameters needed for image-install work
    """

    work: Literal[C.PnpWork.IMAGE] = C.PnpWork.IMAGE


class WorkNetboxConfigParameter(BaseModelConfig):
    """
    Parameters needed for config-upgrade work
    """

    work: Literal[C.PnpWork.NETBOX_CONFIG] = C.PnpWork.NETBOX_CONFIG
    apply_to: Literal["running", "startup"]
    reload: bool
    abort_on_syntax_fault: bool
    save_config: bool = False
    default_interfaces: bool = False


class WorkDefaultConfigParameter(BaseModelConfig):
    """
    Parameters needed for config-upgrade work
    """

    work: Literal[C.PnpWork.DEFAULT_CONFIG] = C.PnpWork.DEFAULT_CONFIG
    config_id: int
    apply_to: Literal["running", "startup"]
    reload: bool
    abort_on_syntax_fault: bool
    save_config: bool = False
    default_interfaces: bool = False


class WorkBackoffParameter(BaseModelConfig):
    """
    Parameters needed for backoff work
    """

    work: Literal[C.PnpWork.BACKOFF] = C.PnpWork.BACKOFF


class WorkByeParameter(BaseModelConfig):
    """
    Parameters needed for bye work
    """

    work: Literal[C.PnpWork.BYE] = C.PnpWork.BYE


class WorkExecParameter(BaseModelConfig):
    """
    Parameters needed for cli-exec work
    """

    work: Literal[C.PnpWork.EXEC] = C.PnpWork.EXEC


class WorkReloadParameter(BaseModelConfig):
    """
    Parameter when reloading a device
    """

    work: Literal[C.PnpWork.RELOAD] = C.PnpWork.RELOAD
    save_config: bool = False


class WorkTerminateParameter(BaseModelConfig):
    """
    Parameters needed for terminate work
    """

    work: Literal[C.PnpWork.TERMINATE] = C.PnpWork.TERMINATE


class WorkFileTransferParameter(BaseModelConfig):
    """
    Parameters needed for filetransfer work
    """

    work: Literal[C.PnpWork.FILETRANSFER] = C.PnpWork.FILETRANSFER


class WorkTopologyParameter(BaseModelConfig):
    """
    Parameters needed for topology work
    """

    work: Literal[C.PnpWork.TOPOLOGY] = C.PnpWork.TOPOLOGY


class WorkWriteMemParameter(BaseModelConfig):
    """
    Parameters needed for write memory work
    """

    work: Literal[C.PnpWork.WRITE_MEM] = C.PnpWork.WRITE_MEM


class WorkWriteEraseParameter(BaseModelConfig):
    """
    Parameters needed for write erase work
    """

    work: Literal[C.PnpWork.WRITE_ERASE] = C.PnpWork.WRITE_ERASE


class WorkGetRunningParameter(BaseModelConfig):
    """
    Parameters needed for get running config work
    """

    work: Literal[C.PnpWork.GET_RUNNING] = C.PnpWork.GET_RUNNING


class WorkCertInstallParameter(BaseModelConfig):
    """
    Parameters needed for certificate install work (label/uri come from config)
    """

    work: Literal[C.PnpWork.CERT_INSTALL] = C.PnpWork.CERT_INSTALL


class WorkCertRemoveParameter(BaseModelConfig):
    """
    Parameters needed for removing the trustpoint (label comes from config)
    """

    work: Literal[C.PnpWork.CERT_REMOVE] = C.PnpWork.CERT_REMOVE


# https://dev.to/james_oconnor_dev/pydantic-v2-discriminator-pattern-for-mcp-return-types-3pnl

WorkParameters = Annotated[
    WorkDeviceInfoParameter
    | WorkImageParameter
    | WorkNetboxConfigParameter
    | WorkDefaultConfigParameter
    | WorkBackoffParameter
    | WorkByeParameter
    | WorkExecParameter
    | WorkReloadParameter
    | WorkTerminateParameter
    | WorkFileTransferParameter
    | WorkTopologyParameter
    | WorkWriteMemParameter
    | WorkWriteEraseParameter
    | WorkGetRunningParameter
    | WorkCertInstallParameter
    | WorkCertRemoveParameter,
    Field(discriminator="work"),
]


class WorkType(BaseModelConfig):
    """
    Used when a device gets new work via "set work" in the UI.
    parameters=None resets the device back to idle (BACKOFF).
    """

    id: int  # device id
    parameters: WorkParameters | None = None
