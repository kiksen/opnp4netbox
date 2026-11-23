from typing import Annotated, Any, Literal, TypeAlias

from pydantic import (
    AliasChoices,
    AliasPath,
    BaseModel,
    Field,
    computed_field,
    field_validator,
    model_validator,
)

from .. import constants as C
from ..helper.udi_parser import parse_udi, parse_udi_or_none
from ..messages import MSG
from ..models import database_models as D
from ..models.pydantic_models import BaseModelConfig

type ResponseUrn = Literal[
    "urn:cisco:pnp:device-info",
    "urn:cisco:pnp:image-install",
    "urn:cisco:pnp:config-upgrade",
    "urn:cisco:pnp:fault",
    "urn:cisco:pnp:cli-exec",
    "urn:cisco:pnp:capability",
    "urn:cisco:pnp:backoff",
    "urn:cisco:pnp:reload",
    "urn:cisco:pnp:topology",
    "urn:cisco:pnp:device-setup",
    "urn:cisco:pnp:certificate-install",
    "urn:cisco:pnp:device-auth",
    "urn:cisco:pnp:token-auth",
]

type RequestUrn = Literal["urn:cisco:pnp:work-info"]


class PnpErrorInfo(BaseModel):
    error_severity: str = Field(alias="errorSeverity")
    error_code: str = Field(alias="errorCode")
    error_message: str = Field(alias="errorMessage")


class PnpWorkRequest(BaseModelConfig):
    """
    Work request - from type <info>! (not request)
    <pnp xmlns="urn:cisco:pnp" version="1.0" udi="PID:C9200CX-8P-2X2G,VID:D0,SN:REMOVED_SECRET_20" sid="d8f5c7c4-5622-443b-bc68-a1624a600e63">
        <info xmlns="urn:cisco:pnp:work-info" correlator="CiscoPnP-1.0-R35.201014-I17-P450-T199672-18">
    """

    udi: str = Field(
        validation_alias=AliasPath("pnp", "@udi"),
    )

    sid: str | None = Field(
        default=None,
        validation_alias=AliasPath("pnp", "@sid"),
    )

    correlator: str = Field(
        default="",
        validation_alias=AliasPath("pnp", "info", "@correlator"),
    )
    request_urn: RequestUrn = Field(
        validation_alias=AliasPath("pnp", "info", "@xmlns"),
    )
    sudi: str | None = Field(
        default=None,
        validation_alias=AliasPath("pnp", "info", "deviceId", "sudi"),
    )

    hostname: str = Field(
        default="",
        validation_alias=AliasPath("pnp", "info", "deviceId", "hostname"),
    )
    auth_required: bool = Field(
        default=False,
        validation_alias=AliasPath("pnp", "info", "deviceId", "authRequired"),
    )
    via_proxy: bool = Field(
        default=False,
        validation_alias=AliasPath("pnp", "info", "deviceId", "viaProxy"),
    )
    security_advise: str = Field(
        default="",
        validation_alias=AliasPath("pnp", "info", "deviceId", "securityAdvise"),
    )

    mac_address: str | None = Field(
        default=None,
        validation_alias=AliasPath("pnp", "info", "deviceId", "macAddress"),
    )

    # fields not from the original request
    ip_address: str = Field(default="0.0.0.0")
    is_https: bool = Field(default=False)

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
    def is_encrypted(self) -> bool:
        # the device only sends securityAdvise when the transport is not secure
        return not self.security_advise.strip()

    @property
    def get_pnp_info(self) -> dict[str, Any]:
        return {
            "correlator": self.correlator,
            "udi": self.udi,
            "sid": self.sid,
            "auth_required": self.auth_required,
            "is_https": self.is_https,
            "via_proxy": self.via_proxy,
            "is_encrypted": self.is_encrypted,
        }

    def create_device(self) -> D.Device:
        device = D.Device()
        device.udi = self.udi
        device.serial_number = self.serial
        device.model_type = self.model_type
        device.ip_address = self.ip_address
        device.correlator = self.correlator
        device.auth_required = self.auth_required
        if self.hostname:
            device.hostname = self.hostname

        return device


class PnpResponse(BaseModelConfig):
    """
    This model returns the answer to an work request cycle to the server.
    """

    udi: str = Field(
        validation_alias=AliasPath(
            "pnp",
            "@udi",
        ),
    )

    sid: str | None = Field(
        default=None,
        validation_alias=AliasPath(
            "pnp",
            "@sid",
        ),
    )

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
            if self.error_info.error_code:
                return f"{self.error_info.error_message} ({self.error_info.error_code})"
            return self.error_info.error_message
        return "error"

    @property
    def get_pnp_info(self) -> dict[str, Any]:
        return {"correlator": self.correlator, "udi": self.udi, "sid": self.sid}


class PnpProfile(BaseModel):
    profile_name: str = Field(alias="@profile-name")
    discover_created: bool = Field(alias="@discovery-created", default=False)
    created_by: str = Field(alias="@created-by", default="")
    protocol: str = Field(
        validation_alias=AliasPath("primary-server", "protocol"), default=""
    )
    server_address: str = Field(
        validation_alias=AliasChoices(
            AliasPath("primary-server", "server-address", "ipv4"),
            AliasPath("primary-server", "server-address", "ipv6"),
            AliasPath("primary-server", "server-address", "host"),
            AliasPath("primary-server", "server-address", "fqdn"),
        ),
        default="",
    )
    port: int | None = Field(
        validation_alias=AliasPath("primary-server", "server-address", "port"),
        default=None,
    )

    @field_validator("port", mode="before")
    @classmethod
    def parse_port(cls, value: Any) -> int | None:
        try:
            return int(value)
        except TypeError, ValueError:
            return None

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

    @computed_field
    @property
    def model_type(self) -> str:
        return parse_udi(self.udi, "model_type")

    @computed_field
    @property
    def serial(self) -> str:
        return parse_udi(self.udi, "serial_number")


class PnpStackInfo(BaseModelConfig):
    stackable: bool = Field(default=False)
    stacked_count: int = Field(alias="stackedCount", default=0)
    stack: list[PnpStackMember] = Field(default_factory=list[PnpStackMember])

    @property
    def is_stack(self) -> bool:
        """True only for a real stack. `stackable` alone just means "can stack"."""
        return self.stackable and (self.stacked_count > 1 or len(self.stack) > 1)

    @field_validator("stack", mode="before")
    @classmethod
    def ensure_list(cls, value: Any) -> list[PnpStackMember]:
        if value is None:
            return []
        if isinstance(value, list):
            return value
        return [value]


class PnpTopologyLocal(BaseModelConfig):
    interface: str
    short_interface: str = Field(alias="shortInterface", default="")
    mac_address: str = Field(alias="macAddress")


class PnpTopologyRemote(BaseModel):
    interface: str
    shortInterface: str = Field(default="")
    macAddress: str
    deviceName: str
    platform: str
    version: str

    # udi is not always provided
    udi: str = Field(default="")

    @field_validator("udi", mode="before")
    @classmethod
    def ensure_string(cls, v: Any) -> str:
        if v is None:
            return ""
        return str(v)

    @computed_field
    @property
    def model_type(self) -> str | None:
        return parse_udi_or_none(self.udi, "model_type")

    @computed_field
    @property
    def serial_number(self) -> str | None:
        return parse_udi_or_none(self.udi, "serial_number")

    @computed_field
    @property
    def hw_version(self) -> str | None:
        return parse_udi_or_none(self.udi, "hw_version")


class PnpTopologyElement(BaseModel):
    local: PnpTopologyLocal
    remote: PnpTopologyRemote


class PnpDeviceInfoResponse(PnpResponse):
    response_urn_discriminator: Literal[C.URN.DEVICEINFO] = C.URN.DEVICEINFO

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

    profile_list: list[PnpProfile] = Field(
        validation_alias=AliasPath("pnp", "response", "profileInfo", "profile"),
        default_factory=list[PnpProfile],
    )

    @field_validator("profile_list", mode="before")
    @classmethod
    def ensure_list(cls, value: Any) -> list[Any]:
        if value is None:
            return []
        if isinstance(value, list):
            return value
        return [value]

    @field_validator("image_file", mode="before")
    @classmethod
    def parse_image_file(cls, value: str):
        if value:
            lvalue = value.split("/")
            return lvalue[-1]
        return value

    stack_info: PnpStackInfo = Field(
        validation_alias=AliasPath("pnp", "response", "stackInfo"),
        default=PnpStackInfo(stackable=False, stackedCount=0, stack=[]),
    )

    @field_validator("stack_info", mode="before")
    @classmethod
    def handle_null_stack_info(cls, value: Any) -> PnpStackInfo:
        if value is None:
            return PnpStackInfo(
                stackable=False,
                stackedCount=0,
                stack=[],
            )
        return value

    @computed_field
    @property
    def device_info(self) -> dict[str, Any]:
        return {
            "software_version": self.software_version,
            "this_profile": self.pnp_profile_name,
            "profile_info": [p.model_dump(mode="json") for p in self.profile_list],
            "stack_info": self.stack_info.model_dump(mode="json"),
        }


class PnpTopologyResponse(PnpResponse):
    response_urn_discriminator: Literal[C.URN.TOPOLOGY] = C.URN.TOPOLOGY

    elements: list[PnpTopologyElement] = Field(
        validation_alias=AliasPath("pnp", "response", "topology", "element"),
        default_factory=list[PnpTopologyElement],
    )

    @field_validator("elements", mode="before")
    @classmethod
    def ensure_list(cls, value: Any) -> list[Any]:
        if value is None:
            return []
        if isinstance(value, list):
            return value
        return [value]


class PnpDialogueLog(BaseModel):
    """
    One entry of execLog: the command (or the reply of a dialogue) that was sent and
    the output the device returned for it.
    """

    sent: str = ""
    received_text: str = Field(
        validation_alias=AliasPath("received", "text"),
        default="",
    )

    # an empty <sent> or <text> element is None
    @field_validator("sent", "received_text", mode="before")
    @classmethod
    def none_to_empty(cls, value: str | None):
        return "" if value is None else value


class PnpExecResponse(PnpResponse):
    response_urn_discriminator: Literal[C.URN.EXEC] = C.URN.EXEC

    # cli-exec has error_info below execLog and not below response (like all other types)
    # fall back to response/errorInfo in case the device reports it there
    error_info: PnpErrorInfo | None = Field(
        validation_alias=AliasChoices(
            AliasPath("pnp", "response", "execLog", "errorInfo"),
            AliasPath("pnp", "response", "errorInfo"),
        ),
        default=None,
    )

    # One entry for the command and one for every reply of a dialogue. xmltodict gives
    # a dict for a single entry and a list for several.
    dialogue_log: list[PnpDialogueLog] = Field(
        validation_alias=AliasPath("pnp", "response", "execLog", "dialogueLog"),
        default_factory=list,
    )

    @field_validator("dialogue_log", mode="before")
    @classmethod
    def ensure_list(cls, value: Any) -> list[Any]:
        if value is None:
            return []
        if isinstance(value, list):
            return value
        return [value]

    @property
    def exec_send(self) -> str:
        """The command (the first entry), the replies of a dialogue are not included."""
        return self.dialogue_log[0].sent if self.dialogue_log else ""

    @property
    def received_text(self) -> str:
        """The output of all entries in the order they were received."""
        texts = [entry.received_text for entry in self.dialogue_log]
        return "\n".join(text for text in texts if text)


class PnpImageResponse(PnpResponse):
    """
    No further fields required
    """

    response_urn_discriminator: Literal[C.URN.IMAGE] = C.URN.IMAGE


class PnpReloadResponse(PnpResponse):
    """
    No further fields required
    """

    response_urn_discriminator: Literal[C.URN.RELOAD] = C.URN.RELOAD


class PnpBackoffResponse(PnpResponse):
    """
    The device confirms a backoff. No further fields required
    """

    response_urn_discriminator: Literal[C.URN.BACKOFF] = C.URN.BACKOFF


class PnpDeviceSetupResponse(PnpResponse):
    """
    No further fields required
    """

    response_urn_discriminator: Literal[C.URN.DEVICE_SETUP] = C.URN.DEVICE_SETUP


class PnpTokenAuthResponse(PnpResponse):
    response_urn_discriminator: Literal[C.URN.TOKEN_AUTH] = C.URN.TOKEN_AUTH

    auth_token: str | None = Field(
        validation_alias=AliasPath("pnp", "response", "auth", "auth-token"),
        default=None,
    )
    token_length: int = Field(
        validation_alias=AliasPath("pnp", "response", "auth", "token-length"),
        default=0,
    )
    token_type: str | None = Field(
        validation_alias=AliasPath("pnp", "response", "auth", "token-type"),
        default=None,
    )


class PnpDeviceAuthResponse(PnpResponse):
    """
    No further fields yet - add them once a real device response is known
    """

    response_urn_discriminator: Literal[C.URN.DEVICE_AUTH] = C.URN.DEVICE_AUTH

    challenge_response: str = Field(
        validation_alias=AliasPath("pnp", "response", "auth", "challenge-response"),
        default="",
    )

    sudi_cert: str = Field(
        validation_alias=AliasPath("pnp", "response", "auth", "sudi-cert"),
        default="",
    )

    encryption_method: str = Field(
        validation_alias=AliasPath("pnp", "response", "auth", "encryption-method"),
        default="",
    )
    hashing_method: str = Field(
        validation_alias=AliasPath("pnp", "response", "auth", "hashing-method"),
        default="",
    )


class PnpCertificateInstallResponse(PnpResponse):
    """
    No further fields required, errors are delivered in errorInfo
    """

    response_urn_discriminator: Literal[C.URN.CERT_INSTALL] = C.URN.CERT_INSTALL


class PnpFaultResponse(PnpResponse):
    response_urn_discriminator: Literal[C.URN.FAULT] = C.URN.FAULT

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
    response_urn_discriminator: Literal[C.URN.CONFIG] = C.URN.CONFIG

    service_log: str = Field(
        validation_alias=AliasPath("pnp", "response", "serviceLog"),
        default="",
    )

    @computed_field
    @property
    def response_result(self) -> str:
        service = f"(Service log: {self.service_log})" if self.service_log else ""

        # service_log_data = parse_service_log(self.service_log)
        # if "status" in service_log_data:
        #     service = service_log_data.get("status")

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
        | PnpBackoffResponse
        | PnpBackoffResponse
        | PnpDeviceSetupResponse
        | PnpTokenAuthResponse
        | PnpDeviceAuthResponse
        | PnpCertificateInstallResponse
        | PnpFaultResponse
        | PnpConfigResponse,
        Field(discriminator="response_urn_discriminator"),
    ]

    @model_validator(mode="before")
    @classmethod
    def inject_response_urn(cls, data: Any) -> Any:
        if isinstance(data, dict) and "pnp" in data:
            urn = (data.get("pnp") or {}).get("response", {}).get("@xmlns")
            return {"root": {**data, "response_urn_discriminator": urn}}
        return data


PnpResponseT: TypeAlias = (
    PnpDeviceInfoResponse
    | PnpTopologyResponse
    | PnpExecResponse
    | PnpImageResponse
    | PnpReloadResponse
    | PnpDeviceSetupResponse
    | PnpTokenAuthResponse
    | PnpDeviceAuthResponse
    | PnpCertificateInstallResponse
    | PnpFaultResponse
    | PnpConfigResponse
)
