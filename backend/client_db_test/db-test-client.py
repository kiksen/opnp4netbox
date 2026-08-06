import re
from pathlib import Path

# from netboxcustom.netboxcustom_async import NetboxAsyncClient
# from pydantic import BaseModel
from rich import print as print

from opnp4nb.helper.files import test_file_loader

# from opnp4nb.crud.base import GetUserType, get_user_or_none
# from opnp4nb.crud.device import get_all_model_types
# from opnp4nb.database import get_db_cli
from opnp4nb.models.pnp_models import (
    PnpEnvelope,
)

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

# filename = "./opnp4nb/example_data/response-topology-list.json"
filename = "./opnp4nb/example_data/response-dev-info-C9200stack-C9200L-48P-4G.json"
filename = "./opnp4nb/example_data/response-topology-list.json"
filename = "./opnp4nb/example_data/response-topology-no-list.json"
# filename = "./opnp4nb/example_data/response-dev-info-C2960cx-one-profile.json"
# filename = "./opnp4nb/example_data/response-dev-info-C2960cx-two-profiles.json"
# filename = "./opnp4nb/example_data/response-dev-info-ERROR-IOSv-urn_cisco_pnp_device-info-response.xml"
filename = "./opnp4nb/example_data/response-config-success-2960X.json"
filename = "./opnp4nb/example_data/response-topology-no-UDI-in-Element.xml"

# ata = test_file_loader(Path(filename))
# res = PnpEnvelope.model_validate(data).root


#     res = build_device_info(d)
#     res = build_pnp_response(d)
#     print(res)
# s
from pydantic import BaseModel, EmailStr


class User(BaseModel):
    email: EmailStr


print(User(email="test@server.local"))  # sollte durchgehen
