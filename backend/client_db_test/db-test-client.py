import asyncio

# from pydantic import BaseModel
from rich import print as print
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from opnp4nb.config import config
from opnp4nb.crud.base import GetUserType, get_user_or_none
from opnp4nb.crud.device import exists_device_byUDI

# from opnp4nb import database as dev


async def main():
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

        print(user)


if __name__ == "__main__":
    asyncio.run(main())

# nb = pynetbox.api(config.NETBOX_ENDPOINT, config.NETBOX_TOKEN)
# engine = create_engine(config.DATABASE_URL, connect_args={"check_same_thread": False})
# SessionLocal = sessionmaker(bind=engine, autocommit=False, expire_on_commit=False)
# db = SessionLocal()

# with open("./opnp4nb/example_data/topology-example1.xml", "r") as f:
#     text = f.read()
# pass
# pnp.WorkResponseData(text)
# pnp.WorkResponseData(text)
# pnp.WorkResponseData(text)
