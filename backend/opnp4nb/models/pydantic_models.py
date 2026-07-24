import re
from datetime import datetime
from re import Match
from typing import Annotated, Any, ClassVar, Dict, List, Literal, Optional
from uuid import UUID

from pydantic import (
    UUID4,
    AliasPath,
    BaseModel,
    EmailStr,
    Field,
    computed_field,
    field_validator,
    model_validator,
)
from pydantic.types import StringConstraints

from .. import constants as C
from ..constants import RE_UDI
from ..pnp.udi_parser import parse_udi


class JWTHeaderEntra(BaseModel):
    typ: Literal["JWT"]
    alg: str
    # x5t: str
    kid: str


class JWTHeaderLocal(BaseModel):
    typ: Literal["JWT"]
    alg: str


class JWKSKey(BaseModel):
    kty: Literal["RSA"]  # Key Type – muss "RSA" sein
    use: Literal["sig"]  # Verwendung – muss "sig" sein
    kid: str  # Key ID
    x5t: str  # X.509 Thumbprint
    n: str  # Modulus (Base64-URL)
    e: str  # Exponent
    x5c: List[str]  # X.509 Certificate Chain
    #    cloud_instance_name: str                      # Zusatzinfo von Microsoft
    issuer: str  # URL der ausstellenden Stelle


# getToken gibt ein Dict von Keys zurück damit diese per lookup geholt werden können
class JWKSKeyList(BaseModel):
    keys: Dict[str, JWKSKey]


# Base token, valid for Entra and local token
class JWTTokenBase(BaseModel):
    aud: str
    # sub: str
    exp: int  # Expiration Time (timestamp)
    iss: str
    oid: UUID  # Object ID (typically a GUID)

    preferred_username: str
    name: str  # Full Name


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

    work: C.PnpWork
    work_status: C.PnpWorkStatus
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
    preferred_username: EmailStr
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
    preferred_username: EmailStr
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
    mdatetime: datetime  # created
    cdatetime: datetime  # modified


class DeviceType(BaseModelConfig):
    device_type: str
    firmware_custom_field: str
    firmware_filename: str | None = ""
    platform: str | None = ""
    flash: str | None = ""
    error: str | None = ""
    image_server: str | None = ""


class PnpTopologyLocal(BaseModelConfig):
    interface: str
    short_interface: str = Field(alias="shortInterface", default="")
    mac_address: str = Field(alias="macAddress")


class PnpTopologyRemote(BaseModel):
    interface: str
    shortInterface: str | None = None
    macAddress: str
    deviceName: str
    platform: str
    version: str

    udi: str | None = None
    model_type: str | None = None
    hw_version: str | None = None
    serial_number: str | None = None

    @model_validator(mode="after")
    def parse_udi_values(self) -> "PnpTopologyRemote":
        if self.udi:
            self.model_type = parse_udi(self.udi, "model_type")
            self.hw_version = parse_udi(self.udi, "hw_version")
            self.serial_number = parse_udi(self.udi, "serial_number")
        return self


class PnpTopologyElement(BaseModel):
    local: PnpTopologyLocal
    remote: PnpTopologyRemote


class PnpErrorInfo(BaseModel):
    errorSeverity: str
    errorCode: str
    errorMessage: str


# "profile": {
#     "@profile-name": "TEST",
#     "@discovery-created": "false",
#     "@created-by": "User",
#     "primary-server": {"protocol": "http", "server-address": {"ipv4": "192.168.178.33", "port": "5000"}}
# }


class PnpProfile(BaseModel):
    # model_config = ConfigDict(populate_by_name=True)
    profile_name: str = Field(alias="@profile-name")
    discover_created: bool = Field(alias="@disovery-created")
    created_by: str = Field(alias="@primary-server")


class PnpStackMember(BaseModel):
    slot: int = 0
    role: str = ""
    udi: str
    mode: str = ""
    priority: int = 0
    mac_address: str = Field(alias="macAddress", default="")
    last_reload_reason: str = Field(alias="lastReloadReason", default="")

    # Regex als Klassenvariable, kein Pydantic-Feld

    @computed_field
    @property
    def model_type(self) -> str:
        return parse_udi(self.udi, "model_type")

    @computed_field
    @property
    def serial(self) -> str:
        return parse_udi(self.udi, "serial_number")


class PnpStackInfo(BaseModelConfig):
    stackable: bool
    stacked_count: int = Field(alias="stackedCount")
    stack: list[PnpStackMember] = Field(default_factory=list[PnpStackMember])


class PnpDeviceInfo(BaseModelConfig):
    software_version: str

    image_file: str

    pnp_profile_name: str  # = Field(alias="this_profile_name")

    primary_chassis_udi: str
    hostname: str
    primary_chassis_udi: str

    @computed_field
    @property
    def model_type(self) -> str | None:
        return parse_udi(self.primary_chassis_udi, "model_type")

    @computed_field
    @property
    def serial(self) -> str | None:
        return parse_udi(self.primary_chassis_udi, "serial_number")

    stack_info: PnpStackInfo


class PnpResponse(BaseModelConfig):
    udi: str = Field(
        validation_alias=AliasPath(
            "pnp",
            "@udi",
        ),
    )

    correlator: str | None = Field(
        default=None,
        validation_alias=AliasPath(
            "pnp",
            "response",
            "@correlator",
        ),
    )

    response_urn: str | None = Field(
        default=None,
        validation_alias=AliasPath(
            "pnp",
            "response",
            "@xmlns",
        ),
    )

    success: bool = Field(validation_alias=AliasPath("pnp", "response", "@success"))

    @field_validator("success", mode="before")
    @classmethod
    def parse_success(cls, value: str) -> bool:
        return value == "1"

    @computed_field
    @property
    def model_type(self) -> str:
        return parse_udi(self.udi, "model_type")

    @computed_field
    @property
    def serial(self) -> str | None:
        return parse_udi(self.udi, "serial_number")
