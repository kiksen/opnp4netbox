import asyncio

from netboxcustom.netboxcustom_async import NetboxAsyncClient

# from pydantic import BaseModel
from rich import print as print
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from opnp4nb.config import config
from opnp4nb.crud.base import GetUserType, get_user_or_none
from opnp4nb.crud.device import exists_device_byUDI
from opnp4nb.netbox.netbox_adapter import NetBoxAdapter

# from opnp4nb import database as dev


async def databaseZeug():
    engine = create_async_engine(
        config.DATABASE_URL,
        echo=True,
    )

    async_session: async_sessionmaker[AsyncSession] = async_sessionmaker(
        bind=engine,
        class_=AsyncSession,
        autocommit=False,
        expire_on_commit=False,
    )
    async with async_session() as db:
        # db = async_session()
        # d = await exists_device_byUDI(db, "PID:WS-C2960CX-8PC-L,VID:V04,SN:REMOVED_SECRET_28")
        user = await get_user_or_none(
            db, "kiksen@gmx.de", GetUserType.preferred_username
        )


async def main():
    device_info_list = [
        {
            "name": "switch",
            "device_type": "C9200L-24P-4G",
            "serial": "hallo",
            "slot": 1,  # optional, Pflicht bei Stacks
        }
    ]

    async with NetboxAsyncClient(config.NETBOX.ENDPOINT, config.NETBOX.TOKEN) as nb:
        device = await nb.createDevices(device_info_list, "bonn", "access")
        pass
    # cisco_config = await ad.get_device_config("REMOVED_SECRET_28")
    print(device)
    pass


if __name__ == "__main__":
    asyncio.run(main())
