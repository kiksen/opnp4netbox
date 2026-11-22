from typing import AsyncGenerator

from fastapi import HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession

from . import database
from .config import config
from .helper.logging_config import logger
from .netbox.netbox_adapter import NetBoxAdapter
from .ports.inventory_port import InventoryPort


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    Used from fastAPI, no asyncconextmanager needed
    """
    async with database.asyncLocalSession() as db:
        yield db


async def require_allowed_ip(request: Request) -> None:
    """
    Router dependency for /pnp/: with PNP_IP_FILTER_ENABLE only sender ips inside
    the netbox prefixes pass. No filter loaded on app.state denies everything.
    """
    if not config.PNP_IP_FILTER_ENABLE:
        return
    ip = request.client.host if request.client else None
    ip_filter = getattr(request.app.state, "ip_filter", None)
    if ip_filter is None or not ip_filter.allows(ip):
        logger.warning(
            f"IP filter: denied {request.method} {request.url.path} from {ip}"
        )
        raise HTTPException(status_code=403, detail="Forbidden")


def get_inventory_adapter(request: Request) -> InventoryPort:
    return NetBoxAdapter(request.app.state.nb)
