from typing import Generic, TypeVar

import pynetbox
from sqlalchemy.orm import Session

from ..models import database_models as D

TWorkData = TypeVar("TWorkData")


class WorkContext(Generic[TWorkData]):
    def __init__(
        self, nb: pynetbox.api, db: Session, data: TWorkData, device: D.Device
    ):
        self.nb = nb
        self.db = db
        self.device: D.Device = device
        self.data: TWorkData = data

    def __str__(self):
        return f">> Device: {self.device} \n>> Data: {self.data}"

    def __repr__(self):
        return self.__str__()
