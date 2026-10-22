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
    "urn:cisco:pnp:reload",
    "urn:cisco:pnp:topology",
    "urn:cisco:pnp:device-setup",
    "urn:cisco:pnp:certificate-install",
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
    ip_address: str = Field(default="0.0.0.0")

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
        device.work = C.PnpWork.BACKOFF
        device.work_status = C.PnpWorkStatus.WAITING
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


class PnpTopologyResponse(PnpResponse):
    response_urn: Literal["urn:cisco:pnp:topology"] = "urn:cisco:pnp:topology"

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


class PnpExecResponse(PnpResponse):
    response_urn: Literal["urn:cisco:pnp:cli-exec"] = "urn:cisco:pnp:cli-exec"

    # cli-exec has error_info below execLog and not below response (like all other types)
    # fall back to response/errorInfo in case the device reports it there
    error_info: PnpErrorInfo | None = Field(
        validation_alias=AliasChoices(
            AliasPath("pnp", "response", "execLog", "errorInfo"),
            AliasPath("pnp", "response", "errorInfo"),
        ),
        default=None,
    )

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

    # if there is an error "text" might be none
    @field_validator("received_text", mode="before")
    @classmethod
    def none_to_empty(cls, value: str | None):
        return "" if value is None else value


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


class PnpDeviceSetupResponse(PnpResponse):
    """
    No further fields required
    """

    response_urn: Literal["urn:cisco:pnp:device-setup"] = "urn:cisco:pnp:device-setup"


class PnpTokenAuthResponse(PnpResponse):
    response_urn: Literal["urn:cisco:pnp:token-auth"] = "urn:cisco:pnp:token-auth"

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

    response_urn: Literal["urn:cisco:pnp:device-auth"] = "urn:cisco:pnp:device-auth"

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

    response_urn: Literal["urn:cisco:pnp:certificate-install"] = (
        "urn:cisco:pnp:certificate-install"
    )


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
        | PnpDeviceSetupResponse
        | PnpTokenAuthResponse
        | PnpDeviceAuthResponse
        | PnpCertificateInstallResponse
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
    | PnpDeviceSetupResponse
    | PnpTokenAuthResponse
    | PnpDeviceAuthResponse
    | PnpCertificateInstallResponse
    | PnpFaultResponse
    | PnpConfigResponse
)


class FlowEntry(BaseModel):
    """
    Ein aus Flow kopierter Eintrag
    """

    work: C.PnpWork
    status: C.FlowStatus = Field(default=C.FlowStatus.PENDING)


class FlowRun(BaseModel):
    name: str  # z. B. "DAY0"
    entries: list[FlowEntry]

    @classmethod
    def from_template(cls, flow: C.Flow) -> "FlowRun":
        return cls(name=flow.name, entries=[FlowEntry(work=w) for w in flow.value])

    @computed_field
    @property
    def status(self) -> C.FlowStatus:
        states = {e.status for e in self.entries}
        if C.FlowStatus.FAILED in states:
            return C.FlowStatus.FAILED
        if C.FlowStatus.CANCELLED in states:
            return C.FlowStatus.CANCELLED
        if states == {C.FlowStatus.FINISHED}:
            return C.FlowStatus.FINISHED
        if states == {C.FlowStatus.PENDING}:
            return C.FlowStatus.PENDING
        return C.FlowStatus.RUNNING

    @property
    def current(self) -> FlowEntry | None:
        """
        Nächster oder aktueller Schritt, der noch ausgeführt werden muss.
        Wenn noch alles auf pending steht, dann kommt der erste Eintrag zurück.
        Wenn running, dann kommt der Eintrag mit running zurück.
        Wenn alles finished ist, dann kommt None

        Zustand                      -> current
        pending, pending, pending	 -> DEVICEINFO
        finished, running, pending	 -> CERT_INSTALL
        finished, finished, pending	 -> DEVICE_AUTH
        finished, finished, finished ->	None (Flow fertig)
        finished, failed, cancelled	 -> None (nichts mehr auszuführen)

        """
        return next(
            (
                e
                for e in self.entries
                if e.status in (C.FlowStatus.PENDING, C.FlowStatus.RUNNING)
            ),
            None,
        )

    def start_next(self) -> FlowEntry | None:
        """Gibt den Schritt zurück, der jetzt ausgeführt werden soll.

        Ein bereits laufender Schritt wird erneut geliefert (Retry).
        """
        entry = self.current
        if entry is not None:
            entry.status = C.FlowStatus.RUNNING
        return entry

    def finish_current(self) -> None:
        entry = self._require_running()
        entry.status = C.FlowStatus.FINISHED

    def fail_current(self) -> None:
        entry = self._require_running()
        entry.status = C.FlowStatus.FAILED
        for e in self.entries:  # Rest abbrechen
            if e.status == C.FlowStatus.PENDING:
                e.status = C.FlowStatus.CANCELLED

    def _require_running(self) -> FlowEntry:
        for e in self.entries:
            if e.status == C.FlowStatus.RUNNING:
                return e
        raise RuntimeError("Kein Schritt läuft")
