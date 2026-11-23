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
from .flow_models import FlowRun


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


class DeviceStats(BaseModel):
    """
    Number of devices, the devices seen in the last minutes (online) and the devices
    in the fast phase of the backoff (they call back every few seconds, so they
    cause most of the load).
    """

    total: int
    online: int
    fast_phase: int
    # moment of the query (UTC), shows the user how old the numbers are
    generated_at: datetime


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
    is_stack: bool = False
    target_version: str | None = None
    version_status: Literal["ok", "outdated", "unknown"] = "unknown"
    pnp_profile_name: str | None
    auth_required: bool = False
    is_https: bool = False

    work: C.PnpWork
    work_status: C.PnpWorkStatus
    work_parameters: dict[str, Any] | None = None
    flow_run_id: int | None = None
    flow_run: FlowRun | None = None

    topology: list[dict[str, Any]] | None
    deviceinfo: dict[str, Any] | None = None


class Role(BaseModelConfig):
    id: int
    role: C.UserRoles
    description: str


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


class EntraGroup(BaseModel):
    id: UUID
    name: str


class EntraUser(BaseModel):
    oid: UUID
    name: str
    preferred_username: str
    mail: str | None = None
    groups: list[str]
    already_added: bool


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


class PnpIpFilterNetwork(BaseModelConfig):
    """One prefix of the /pnp/ ip filter with the netbox data it came from."""

    prefix: str
    description: str = ""
    role: str | None = None
    vlan_vid: int | None = None
    vlan_name: str | None = None
    status: str | None = None
    tenant: str | None = None
    site: str | None = None  # site slug, only if the netbox scope is a dcim.site
    source_filter: dict[str, Any] = {}


class PnpIpFilter(BaseModelConfig):
    """
    State of the /pnp/ ip filter. enabled and not loaded means: every ip is denied.
    """

    filter_enabled: bool
    loaded: bool
    loaded_at: datetime | None = None
    filters: list[dict[str, Any]] = []
    include: list[PnpIpFilterNetwork] = []
    exclude: list[PnpIpFilterNetwork] = []


class SiteAssignmentError(BaseModelConfig):
    """A filter whose netbox lookup failed."""

    filter: dict[str, Any]
    message: str


class SiteAssignment(BaseModelConfig):
    """
    The prefixes matched by NETBOX__SITE_PREFIX_FILTER, read live from netbox. A prefix
    without site has no dcim.site scope. With an empty filter only total is set.
    """

    loaded_at: datetime
    filter: dict[str, Any] = {}
    total: int = 0
    networks: list[PnpIpFilterNetwork] = []
    default_site: str | None = None  # site slug used for prefixes without site
    errors: list[SiteAssignmentError] = []


class TrustedCa(BaseModelConfig):
    """
    Read model of a trusted SUDI CA certificate (table "trusted_ca").
    """

    id: int
    name: str
    pem: str
    fingerprint_sha256: str
    subject: str
    issuer: str
    not_after: datetime
    created: datetime


class NewTrustedCa(BaseModel):
    """
    Body of POST /trusted-cas - one PEM certificate or a whole PEM bundle.
    name is only used for a single certificate, bundle entries are named after their subject.
    """

    pem: Annotated[str, StringConstraints(min_length=1, max_length=1_000_000)]
    name: (
        Annotated[str, StringConstraints(max_length=255, strip_whitespace=True)] | None
    ) = None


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
    # target software version (netbox custom field)
    firmware_version: str | None = ""
    # ios or ios-xe
    platform: str | None = ""
    flash: str | None = ""
    error: str | None = ""
    image_server: str | None = ""
    in_netbox: bool = False
    synced_at: datetime | None = None
