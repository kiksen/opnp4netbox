from typing import AsyncGenerator

from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession

from . import database
from .netbox.netbox_adapter import NetBoxAdapter
from .ports.inventory_port import InventoryPort


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    Used from fastAPI, no asyncconextmanager needed
    """
    async with database.asyncLocalSession() as db:
        yield db


def get_inventory_adapter(request: Request) -> InventoryPort:
    return NetBoxAdapter(request.app.state.nb)
