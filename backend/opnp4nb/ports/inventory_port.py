import abc
from typing import Any

from netboxcustom.models import VirtualChassis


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
            NotFoundError: No prefix found for the IP.
            NotFoundError: Lookup failed (e.g. multiple sites, ambiguous result).
        """

    @abc.abstractmethod
    async def find_site_for_ip_full(
        self, ip: str, prefix_filter: dict[str, str] | None = None
    ) -> tuple[str, str]:
        """
        Like find_site_for_ip but also returns the matched subnet.

        Returns: (site_slug, subnet)  e.g. ("berlin-dc1", "10.10.0.0/16")

        Raises:
            NotFoundError: No prefix found for the IP.
            MissingValueError: Prefix found but has no site scope.
        """

    @abc.abstractmethod
    async def get_prefixes(self, api_filter: dict[str, Any]) -> list[dict[str, Any]]:
        """
        Return all prefixes matching the inventory api filter, as the inventory
        returns them (key "prefix" = CIDR, plus role, vlan, description, ...).

        Raises:
            UnreachbleError: Inventory not reachable.
        """

    @abc.abstractmethod
    async def device_exists(
        self, serial: str, device_type: str | None = None
    ) -> dict[str, Any]:
        """
        Return device dict if the device exists in inventory.

        Raises:
            NotFoundError: Device not found.
            NotFoundError: Multiple devices match the serial.
        """

    @abc.abstractmethod
    async def get_vc_members(self, device_id: int) -> VirtualChassis:
        """
        Return the virtual chassis (master and members with position and priority)
        of the device with the given inventory id.

        Raises:
            NotFoundError: Device not found or not part of a virtual chassis.
            UnreachbleError: Inventory not reachable.
        """

    @abc.abstractmethod
    async def get_device_config(self, serial: str) -> str:
        """
        Return the rendered configuration for the device identified by serial.

        Raises:
            NotFoundError: Device not found.
        """

    @abc.abstractmethod
    async def create_devices(
        self,
        device_info_list: list[dict[str, Any]],
        site_slug: str,
        role_slug: str,
        device_create_args: dict[str, Any] | None = None,
        create_vc: bool = False,
        default_device_names: None | list[str] = None,
    ) -> list[dict[str, Any]]:
        """
        Create one or more devices in inventory.

        For stacks (len > 1) with create_vc=True a virtual chassis is created
        and all members are attached.

        Raises:
            ChangeError: Creation of one or more devices failed.
            NotFoundError: Required reference object (site, role, device-type) not found.
        """

    @abc.abstractmethod
    async def get_device_types_by_names(
        self,
        device_types: list[str],
        cf_firmware_field: str = "firmware_filename",
        cf_version_field: str | None = None,
    ) -> list[Any]:
        """
        Return a list of device-type objects for the given model_types.

        The firmware filename is expected in custom_fields[cf_firmware_field],
        the optional target version in custom_fields[cf_version_field].
        A model_type which can not be resolved is returned with its error set.

        Raises:
            NotFoundError: Model not found.
            WrongValueError: Firmware field missing from device-type.
        """
