from typing import Generic, TypeVar

from sqlalchemy.ext.asyncio import AsyncSession

from ..models import database_models as D

# from ..netbox.netbox_adapter import NetBoxAdapter
from ..ports.inventory_port import InventoryPort

TWorkData = TypeVar("TWorkData")


class WorkContext(Generic[TWorkData]):
    def __init__(
        self, nb: InventoryPort, db: AsyncSession, data: TWorkData, device: D.Device
    ):
        self.nb = nb
        self.db = db
        self.device: D.Device = device
        self.data: TWorkData = data

    def __str__(self):
        return f">> Device: {self.device} \n>> Data: {self.data}"

    def __repr__(self):
        return self.__str__()
