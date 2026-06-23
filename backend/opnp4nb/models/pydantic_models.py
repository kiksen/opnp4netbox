from datetime import datetime
from typing import Annotated, Any, Dict, List, Literal, Optional
from uuid import UUID

from pydantic import UUID4, BaseModel, EmailStr, Field
from pydantic.types import StringConstraints

from .. import constants as C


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

    model_config = {"from_attributes": True}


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


class PnpLog(BaseModelConfig):
    id: int
    timestamp: datetime
    message: str | None = None
    data: dict[str, Any] | None = None


#
# <interface>TwentyFiveGigE1/0/11</interface>
# <macAddress>ccca.dd61.654b</macAddress>
# <deviceName>SWITCH_3.local</deviceName>
# <platform>cisco C9500-48Y4C</platform>
# <version>Cisco IOS Software [Dublin], Catalyst L3 Switch Software (CAT9K_IOSXE), Version 17.12.4, RELEASE SOFTWARE (fc3)
# Technical Support: http://www.cisco.com/techsupport
# Copyright (c) 1986-2024 by Cisco Systems, Inc.
# Compiled Tue 23-Jul-24 09:40 by mcpre</version>
# <udi>PID:C9500-48Y4C,VID:V08,SN:REMOVED_SECRET_14</udi>
#
# class TopologyElement(BaseModel):
#     local_interface: str
#     local_short_int: str
#     local_mac: str
#     remote_interface: str
#     remote_mac: str
#     remote_hostname: str
#     remote_platform: str
#     remote_version: str
#     remote_model_type: str
#     remote_serial: str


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
