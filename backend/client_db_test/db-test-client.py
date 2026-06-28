import asyncio
import json

from pydantic import RootModel

# from netboxcustom.netboxcustom_async import NetboxAsyncClient
# from pydantic import BaseModel
from rich import print as print

from opnp4nb.crud.base import GetUserType, get_user_or_none
from opnp4nb.crud.device import get_all_model_types
from opnp4nb.database import get_db_cli
from opnp4nb.models.pydantic_models import PnpTopologyElement
from opnp4nb.pnp.builders import build_topology

# async def databaseZeug():
#     async with get_db_cli() as db:
#         # d = await exists_device_byUDI(db, "PID:WS-C2960CX-8PC-L,VID:V04,SN:REMOVED_SECRET_28")
#         user = await get_user_or_none(
#             db, "test@test.de", GetUserType.preferred_username
#         )

#         mt = await get_all_model_types(db)

#         print(mt)


# async def main():
#     await databaseZeug()


# if __name__ == "__main__":
#     asyncio.run(main())

# filename = "./opnp4nb/example_data/response-topology-list.txt"
filename = "./opnp4nb/example_data/response-topology-no-list.txt"


with open(filename) as f:
    d = json.load(f)
    print(d)
    res = build_topology(d)

    print(res)

    pass
