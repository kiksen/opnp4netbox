from typing import Any

from netboxcustom.exceptions import (
    NetboxCustomConnectionError,
    NetboxCustomCreateDeviceError,
    NetboxCustomHttpError,
    NetboxCustomLookupError,
    NetboxCustomNotFoundError,
    NetboxScopeTypeNotFound,
)
from netboxcustom.models import DeviceType, VirtualChassis
from netboxcustom.netboxcustom_async import AsyncNetboxCustom

from ..exceptions import (
    ChangeError,
    MissingValueError,
    NotFoundError,
    UnreachbleError,
    WrongValueError,
)
from ..models import pydantic_models as P
from ..ports.inventory_port import InventoryPort


class NetBoxAdapter(InventoryPort):
    """Thin wrapper over NetboxAsyncClient implementing InventoryPort."""

    def __init__(self, nb: AsyncNetboxCustom) -> None:
        self._nb = nb

    # ------------------------------------------------------------------
    # Sites
    # ------------------------------------------------------------------

    async def get_sites(self) -> list[dict[str, Any]]:
        try:
            return await self._nb.get_site_list()
        except NetboxScopeTypeNotFound as e:
            raise MissingValueError(str(e)) from e
        except NetboxCustomLookupError as e:
            raise NotFoundError(str(e)) from e
        except NetboxCustomConnectionError as e:
            raise UnreachbleError(str(e))

    # ------------------------------------------------------------------
    # IP / Prefix → Site
    # ------------------------------------------------------------------

    async def find_site_for_ip(
        self, ip: str, prefix_filter: dict[str, str] | None = None
    ) -> str:
        try:
            return await self._nb.lookup_site_by_ip(ip, prefix_filter)
        except NetboxScopeTypeNotFound as e:
            raise MissingValueError(str(e)) from e
        except NetboxCustomLookupError as e:
            raise NotFoundError(str(e)) from e
        except NetboxCustomConnectionError as e:
            raise UnreachbleError(str(e))

    async def find_site_for_ip_full(
        self, ip: str, prefix_filter: dict[str, str] | None = None
    ) -> tuple[str, str]:
        try:
            result = await self._nb.lookup_site_by_ip_full(ip, prefix_filter)
            return result.site_slug, result.subnet
        except NetboxScopeTypeNotFound as e:
            raise MissingValueError(str(e)) from e
        except NetboxCustomLookupError as e:
            raise NotFoundError(str(e)) from e
        except NetboxCustomConnectionError as e:
            raise UnreachbleError(str(e))

    async def get_prefixes(self, api_filter: dict[str, Any]) -> list[dict[str, Any]]:
        try:
            # netboxcustom has no public prefix list call yet
            prefix_list: list[dict[str, Any]] = await self._nb._fetch_all(
                "ipam/prefixes/", api_filter
            )
        except NetboxCustomHttpError as e:
            # a rejected request (e.g. an unknown filter value) is a wrong
            # configuration, 401, 403 and 5xx mean netbox itself is not usable
            if 400 <= e.status_code < 500 and e.status_code not in (401, 403):
                raise WrongValueError(str(e))
            raise UnreachbleError(str(e))
        except NetboxCustomConnectionError as e:
            raise UnreachbleError(str(e))
        return prefix_list

    # ------------------------------------------------------------------
    # Device existence
    # ------------------------------------------------------------------

    async def device_exists(
        self, serial: str, device_type: str | None = None
    ) -> dict[str, Any]:
        try:
            return await self._nb.device_exists_bySerial(serial, device_type)
        except NetboxCustomNotFoundError as e:
            raise NotFoundError(str(e)) from e
        except NetboxCustomLookupError as e:
            raise NotFoundError(str(e)) from e
        except NetboxCustomConnectionError as e:
            raise UnreachbleError(str(e))

    async def get_vc_members(self, device_id: int) -> VirtualChassis:
        try:
            return await self._nb.get_vc_members_by_device_id(device_id)
        except (NetboxCustomNotFoundError, NetboxCustomLookupError) as e:
            raise NotFoundError(str(e)) from e
        except NetboxCustomConnectionError as e:
            raise UnreachbleError(str(e))

    # ------------------------------------------------------------------
    # Device config (rendered)
    # ------------------------------------------------------------------

    async def get_device_config(self, serial: str) -> str:
        try:
            return await self._nb.get_rendered_config_bySerial(serial)
        except NetboxCustomNotFoundError as e:
            raise NotFoundError(str(e)) from e
        except NetboxCustomLookupError as e:
            raise NotFoundError(str(e)) from e
        except NetboxCustomConnectionError as e:
            raise UnreachbleError(str(e))

    # ------------------------------------------------------------------
    # Device creation (incl. optional virtual-chassis / stack)
    # ------------------------------------------------------------------

    async def create_devices(
        self,
        device_info_list: list[dict[str, Any]],
        site_slug: str,
        role_slug: str,
        device_create_args: dict[str, Any] | None = None,
        create_vc: bool = False,
        default_device_names: None | list[str] = None,
    ) -> list[dict[str, Any]]:

        # needs to be a list
        if default_device_names is None:
            default_device_names = []

        try:
            return await self._nb.createDevices(
                device_info_list=device_info_list,
                site_slug=site_slug,
                role_slug=role_slug,
                device_create_args=device_create_args,
                create_vc=create_vc,
                default_device_names=default_device_names,
                compare_lowercase=True,
            )
        except NetboxCustomNotFoundError as e:
            raise NotFoundError(str(e)) from e

        except NetboxCustomCreateDeviceError as e:
            raise ChangeError(str(e)) from e
        except NetboxCustomLookupError as e:
            raise NotFoundError(str(e)) from e
        except NetboxCustomConnectionError as e:
            raise UnreachbleError(str(e))

    # ------------------------------------------------------------------
    # Model type bulk lookup (by slug)
    # ------------------------------------------------------------------

    async def get_device_types_by_names(
        self,
        device_types: list[str],
        cf_firmware_field: str = "firmware_filename",
        cf_version_field: str | None = None,
    ) -> list[DeviceType]:
        try:
            return await self._nb.get_device_types_by_names(
                device_types, cf_firmware_field, cf_version_field
            )
        except NetboxCustomConnectionError as e:
            raise UnreachbleError(str(e)) from e

    async def load_rendered_config(
        self, hostname: str, serial_number: str
    ) -> P.DeviceConfig:

        # load master config if a VC is found! It has usually all interfaces
        config_str = await self._nb.get_rendered_config_bySerial(
            serial_number, load_vc_master=True
        )

        return P.DeviceConfig(name=hostname, filename="", config=config_str.split("\n"))
