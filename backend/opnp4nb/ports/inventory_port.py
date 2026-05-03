import abc
from typing import Any


class InventoryErrorBase(Exception):
    """Base exception for inventory operations (replaces NetboxCustomBase)."""

    def __init__(self, message: str, **kwargs: dict[str, Any]):

        self.message = message
        self.status_code: int = 500
        self.extra = kwargs
        self.status = "1"  # soll String sein!

    def __str__(self):
        result = f"{self.message} ({self.status_code})"
        if self.extra:
            extra_str = " ["
            for k, v in self.extra.items():
                extra_str += f"{k}={v} "
            extra_str = extra_str.rstrip()
            extra_str += "]"
            result += extra_str
        return result

    def as_dict(self) -> dict[str, Any]:
        result: dict[str, Any] = {
            "message": self.message,
            "status_code": self.status_code,
            "status": self.status,
        }
        result.update(self.extra)
        return result


class InventoryNotFoundError(InventoryErrorBase):
    """Object not found in inventory (replaces NetboxCustomNotFoundError)."""

    def __init__(self, message: str):
        self.message = message
        super().__init__(f"{message}")
        self.status_code = 404


class InventoryLookupError(InventoryErrorBase):
    """Ambiguous or failed lookup (replaces NetboxCustomLookupError)."""

    def __init__(self, message: str):
        self.message = message
        super().__init__(f"{message}")
        self.status_code = 404


class InventoryCreateError(InventoryErrorBase):
    """Failed to create object in inventory (replaces NetboxCustomCreateDeviceError)."""

    def __init__(self, message: str):
        self.message = message
        super().__init__(f"{message}")
        self.status_code = 404


class InventoryFieldMissingError(InventoryErrorBase):
    """Required field missing from inventory response."""

    def __init__(self, message: str):
        self.message = message
        super().__init__(f"{message}")
        self.status_code = 404


class InventoryPort(abc.ABC):
    """
    Abstract port for CMDB/inventory operations.

    Implementations: NetBoxAdapter, NautobotAdapter, MockInventoryAdapter, ...
    """

    @abc.abstractmethod
    async def get_sites(self) -> list[dict[str, Any]]:
        """Return all sites."""

    @abc.abstractmethod
    async def find_site_for_ip(
        self, ip: str, prefix_filter: dict[str, str] | None = None
    ) -> str:
        """
        Resolve the site slug for a given IP address by looking up the containing prefix.

        Raises:
            InventoryNotFoundError: No prefix found for the IP.
            InventoryLookupError: Lookup failed (e.g. multiple sites, ambiguous result).
        """

    @abc.abstractmethod
    async def device_exists(
        self, serial: str, device_type: str | None = None
    ) -> dict[str, Any]:
        """
        Return device dict if the device exists in inventory.

        Raises:
            InventoryNotFoundError: Device not found.
            InventoryLookupError: Multiple devices match the serial.
        """

    @abc.abstractmethod
    async def get_device_config(self, serial: str) -> str:
        """
        Return the rendered configuration for the device identified by serial.

        Raises:
            InventoryNotFoundError: Device not found.
        """

    @abc.abstractmethod
    async def create_devices(
        self,
        device_info_list: list[dict[str, Any]],
        site_slug: str,
        role_slug: str,
        device_create_args: dict[str, Any] | None = None,
        create_vc: bool = False,
    ) -> list[dict[str, Any]]:
        """
        Create one or more devices in inventory.

        For stacks (len > 1) with create_vc=True a virtual chassis is created
        and all members are attached.

        Raises:
            InventoryCreateError: Creation of one or more devices failed.
            InventoryNotFoundError: Required reference object (site, role, device-type) not found.
        """

    @abc.abstractmethod
    async def find_firmware_for_model(
        self, model_type: str, firmware_field: str = "firmware_filename"
    ) -> dict[str, Any]:
        """
        Return the device-type dict for the given model.

        The firmware filename is expected in custom_fields[firmware_field].

        Raises:
            InventoryNotFoundError: Model not found.
            InventoryFieldMissingError: Firmware field missing from device-type.
        """
