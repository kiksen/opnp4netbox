from typing import Any, Generic, TypeVar

from sqlalchemy.ext.asyncio import AsyncSession

# from ..netbox.netbox_adapter import NetBoxAdapter
from ..ports.inventory_port import InventoryPort
from . import database_models as D
from .pnp_models import PnpResponse, PnpWorkRequest

TWorkData = TypeVar("TWorkData", bound=PnpWorkRequest | PnpResponse)


class WorkContext(Generic[TWorkData]):
    def __init__(
        self, nb: InventoryPort, db: AsyncSession, data: TWorkData, device: D.Device
    ):
        self.nb = nb
        self.db = db
        self.device: D.Device = device
        self.data: TWorkData = data

    @property
    def pnp_info(self) -> dict[str, Any]:
        """Template data of the message with the server-side sid of the device."""
        return self.data.get_pnp_info | {"sid": self.device.sid}

    def __str__(self):
        return f">> Device: {self.device} \n>> Data: {self.data}"

    def __repr__(self):
        return self.__str__()
