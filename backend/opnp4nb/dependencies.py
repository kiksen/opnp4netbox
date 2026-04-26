from typing import AsyncGenerator

from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession

from .database import asyncLocalSession
from .netbox.netbox_adapter import NetBoxAdapter


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    Used from fastAPI, no asyncconextmanager needed
    """
    async with asyncLocalSession() as db:
        yield db


def get_netbox_adapter(request: Request) -> NetBoxAdapter:
    return NetBoxAdapter(request.app.state.nb)
