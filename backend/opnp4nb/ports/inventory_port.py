import abc
from typing import Any


class InventoryError(Exception):
    """Base exception for inventory operations (replaces NetboxCustomBase)."""


class InventoryNotFoundError(InventoryError):
    """Object not found in inventory (replaces NetboxCustomNotFoundError)."""


class InventoryLookupError(InventoryError):
    """Ambiguous or failed lookup (replaces NetboxCustomLookupError)."""


class InventoryCreateError(InventoryError):
    """Failed to create object in inventory (replaces NetboxCustomCreateDeviceError)."""


class InventoryFieldMissingError(InventoryError):
    """Required field missing from inventory response."""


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
