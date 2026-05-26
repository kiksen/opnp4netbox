import asyncio

# from netboxcustom.netboxcustom_async import NetboxAsyncClient
# from pydantic import BaseModel
from rich import print as print
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from opnp4nb.config import config
from opnp4nb.crud.base import GetUserType, get_user_or_none
from opnp4nb.crud.device import exists_device_byUDI
from opnp4nb.crud.user import reset_user_password
from opnp4nb.models import pydantic_models as P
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
            db, "test@test.de", GetUserType.preferred_username
        )

        data = {"id": user.id, "password_clear": "testtest"}

        reset = P.ResetPassword.model_validate(data)
        password = await reset_user_password(db, reset)

        print(password)


async def main():
    await databaseZeug()

    pass


if __name__ == "__main__":
    asyncio.run(main())
