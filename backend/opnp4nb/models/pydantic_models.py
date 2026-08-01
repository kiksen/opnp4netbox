from datetime import datetime
from typing import Annotated, Any, Dict, List, Literal, Optional, TypeAlias
from uuid import UUID

from pydantic import (
    UUID4,
    AliasChoices,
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
from ..helper.udi_parser import parse_udi
from ..messages import MSG
from ..models import database_models as D

type ResponseUrn = Literal[
    "urn:cisco:pnp:device-info",
    "urn:cisco:pnp:image-install",
    "urn:cisco:pnp:config-upgrade",
    "urn:cisco:pnp:fault",
    "urn:cisco:pnp:cli-exec",
    "urn:cisco:pnp:capability",
    "urn:cisco:pnp:reload",
    "urn:cisco:pnp:topology",
]

type RequestUrn = Literal["urn:cisco:pnp:work-info"]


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


class PnpWorkRequest(BaseModelConfig):
    udi: str = Field(
        validation_alias=AliasPath("pnp", "@udi"),
    )
    correlator: str = Field(
        default="",
        validation_alias=AliasPath("pnp", "info", "@correlator"),
    )
    request_urn: RequestUrn = Field(
        validation_alias=AliasPath("pnp", "info", "@xmlns"),
    )
    hostname: str = Field(
        default="",
        validation_alias=AliasPath("pnp", "info", "deviceId", "hostname"),
    )
    mac_address: str | None = Field(
        default=None,
        validation_alias=AliasPath("pnp", "info", "deviceId", "macAddress"),
    )
    ip_address: str = Field(default="0.0.0.0")

    @computed_field
    @property
    def model_type(self) -> str:
        return parse_udi(self.udi, "model_type")

    @computed_field
    @property
    def serial(self) -> str:
        return parse_udi(self.udi, "serial_number")

    @property
    def get_pnp_info(self) -> dict[str, Any]:
        return {"correlator": self.correlator, "udi": self.udi}

    def create_device(self) -> D.Device:
        device = D.Device()
        device.udi = self.udi
        device.serial_number = self.serial
        device.model_type = self.model_type
        device.ip_address = self.ip_address
        device.correlator = self.correlator
        device.work = C.PnpWork.BACKOFF
        device.work_status = C.PnpWorkStatus.WAITING
        if self.hostname:
            device.hostname = self.hostname

        return device


class PnpResponse(BaseModelConfig):
    udi: str = Field(
        validation_alias=AliasPath(
            "pnp",
            "@udi",
        ),
    )
    # correclator needs to be str | None -> "fault" has no correlator
    correlator: str = Field(
        default="",
        validation_alias=AliasPath(
            "pnp",
            "response",
            "@correlator",
        ),
    )

    response_urn: ResponseUrn = Field(
        validation_alias=AliasPath(
            "pnp",
            "response",
            "@xmlns",
        ),
    )

    success: bool = Field(
        validation_alias=AliasPath("pnp", "response", "@success"),
        default=False,
    )

    error_info: PnpErrorInfo | None = Field(
        validation_alias=AliasPath("pnp", "response", "errorInfo"), default=None
    )

    ip_address: str = Field(default="0.0.0.0")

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
    def serial(self) -> str:
        return parse_udi(self.udi, "serial_number")

    @computed_field
    @property
    def response_result(self) -> str:
        if self.success:
            return "success"
        if self.error_info:
            return self.error_info.error_message
        return "error"

    @property
    def get_pnp_info(self) -> dict[str, Any]:
        return {"correlator": self.correlator, "udi": self.udi}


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
    error_severity: str = Field(alias="errorSeverity")
    error_code: str = Field(alias="errorCode")
    error_message: str = Field(alias="errorMessage")


class PnpProfile(BaseModel):
    profile_name: str = Field(alias="@profile-name")
    discover_created: bool = Field(alias="@discovery-created", default=False)
    created_by: str = Field(alias="@created-by", default="")

    @field_validator("discover_created", mode="before")
    @classmethod
    def parse_bool(cls, value: Any) -> bool:
        if isinstance(value, str):
            return value.lower() == "true"
        return bool(value)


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


class PnpDeviceInfoResponse(PnpResponse):
    response_urn: Literal["urn:cisco:pnp:device-info"] = "urn:cisco:pnp:device-info"

    software_version: str = Field(
        validation_alias=AliasPath("pnp", "response", "imageInfo", "versionString"),
        default="",
    )
    image_file: str = Field(
        validation_alias=AliasPath("pnp", "response", "imageInfo", "imageFile"),
        default="",
    )

    hostname: str = Field(
        validation_alias=AliasPath("pnp", "response", "hardwareInfo", "hostname"),
        default="",
    )

    pnp_profile_name: str = Field(
        validation_alias=AliasChoices(
            AliasPath("pnp", "response", "thisProfileName"),
            AliasPath("pnp", "response", "profileInfo", "profile", "@profile-name"),
            AliasPath("pnp", "response", "profileInfo", "profile", 0, "@profile-name"),
        ),
        default="",
    )

    # returns always a list
    profile_list: list[PnpProfile] = Field(
        validation_alias=AliasPath("pnp", "response", "profileInfo", "profile"),
        default_factory=list[PnpProfile],
    )

    @field_validator("profile_list", mode="before")
    @classmethod
    def ensure_list(cls, value: Any) -> list[Any]:
        if isinstance(value, list):
            return value
        else:
            return [value]

    @field_validator("image_file", mode="before")
    @classmethod
    def parse_image_file(cls, value: str):
        if value:
            lvalue = value.split("/")
            return lvalue[-1]
        return value

    # primary_chassis_udi: str | None = None
    # if no stackInfo is found return an empty stackInfo Object
    stack_info: PnpStackInfo = Field(
        validation_alias=AliasPath("pnp", "response", "stackInfo"),
        default=PnpStackInfo(stackable=False, stackedCount=0, stack=[]),
    )


class PnpTopologyResponse(PnpResponse):
    response_urn: Literal["urn:cisco:pnp:topology"] = "urn:cisco:pnp:topology"

    elements: list[PnpTopologyElement] = Field(
        validation_alias=AliasPath("pnp", "response", "topology", "element"),
        default_factory=list[PnpTopologyElement],
    )

    @field_validator("elements", mode="before")
    @classmethod
    def ensure_list(cls, value: Any) -> list[Any]:
        if isinstance(value, list):
            return value
        else:
            return [value]


class PnpExecResponse(PnpResponse):
    response_urn: Literal["urn:cisco:pnp:cli-exec"] = "urn:cisco:pnp:cli-exec"

    exec_send: str = Field(
        validation_alias=AliasPath("pnp", "response", "execLog", "dialogueLog", "sent"),
        default="",
    )
    received_text: str = Field(
        validation_alias=AliasPath(
            "pnp", "response", "execLog", "dialogueLog", "received", "text"
        ),
        default="",
    )


class PnpImageResponse(PnpResponse):
    """
    No further fields required
    """

    response_urn: Literal["urn:cisco:pnp:image-install"] = "urn:cisco:pnp:image-install"


class PnpReloadResponse(PnpResponse):
    """
    No further fields required
    """

    response_urn: Literal["urn:cisco:pnp:reload"] = "urn:cisco:pnp:reload"


class PnpFaultResponse(PnpResponse):
    response_urn: Literal["urn:cisco:pnp:fault"] = "urn:cisco:pnp:fault"

    fault_code: str = Field(
        validation_alias=AliasPath("pnp", "response", "fault", "faultcode"),
        default="",
    )
    fault_string: str = Field(
        validation_alias=AliasPath("pnp", "response", "fault", "faultstring"),
        default="",
    )
    details: str = Field(
        validation_alias=AliasPath(
            "pnp", "response", "fault", "detail", "XSVC-ERR:error", "XSVC-ERR:details"
        ),
        default="",
    )


class PnpConfigResponse(PnpResponse):
    response_urn: Literal["urn:cisco:pnp:config-upgrade"] = (
        "urn:cisco:pnp:config-upgrade"
    )

    service_log: str = Field(
        validation_alias=AliasPath("pnp", "response", "serviceLog"),
        default="",
    )

    @computed_field
    @property
    def response_result(self) -> str:
        service = f"(Service log: {self.service_log})" if self.service_log else ""

        if self.success:
            return MSG.PNP.CONFIG_UPGRADE_SUCCESS.format(message=service)
        if self.error_info:
            return f"{self.error_info.error_message}{service}"
        return "error"


class PnpEnvelope(BaseModel):
    root: Annotated[
        PnpDeviceInfoResponse
        | PnpExecResponse
        | PnpTopologyResponse
        | PnpImageResponse
        | PnpReloadResponse
        | PnpFaultResponse
        | PnpConfigResponse,
        Field(discriminator="response_urn"),
    ]

    @model_validator(mode="before")
    @classmethod
    def inject_response_urn(cls, data: Any) -> Any:
        if isinstance(data, dict) and "pnp" in data:
            urn = (data.get("pnp") or {}).get("response", {}).get("@xmlns")
            return {"root": {**data, "response_urn": urn}}
        return data


PnpResponseT: TypeAlias = (
    PnpDeviceInfoResponse
    | PnpTopologyResponse
    | PnpExecResponse
    | PnpImageResponse
    | PnpReloadResponse
    | PnpFaultResponse
    | PnpConfigResponse
)
