from typing import Generic, TypeVar

from sqlalchemy.ext.asyncio import AsyncSession

# from ..netbox.netbox_adapter import NetBoxAdapter
from ..ports.inventory_port import InventoryPort
from . import database_models as D

TWorkData = TypeVar("TWorkData")


class WorkContext(Generic[TWorkData]):
    def __init__(
        self, nb: InventoryPort, db: AsyncSession, data: TWorkData, device: D.Device
    ):
        self.nb = nb
        self.db = db
        self.device: D.Device = device
        self.data: TWorkData = data
        # set by a response handler which inserted steps to fix a failed step
        self.recovered: bool = False

    def __str__(self):
        return f">> Device: {self.device} \n>> Data: {self.data}"

    def __repr__(self):
        return self.__str__()
