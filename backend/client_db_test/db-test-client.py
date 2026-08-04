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

s = "PNP-BK-UTIL (2): status=[PnP Running Config Upgrade Service done via backup successfully.], run-by=[pid=618, pname=XEP_wlc, time=18:20:12 UTC Mon Aug 3 2026], src-file-path=[http://192.168.178.70:8000/api/v1/download/config/uuid/183c7e11-bfcf-4ba7-9bfd-0af0031dcb68] (name-len=91), src-backup-path=[/pnp-info/pnp-tmp-config-backup] (backup-size=209), dest-backup-path=[-] (backup-size=0), dest-file-path=[system:/running-config], dst-filesize=[1], expected-filesize=[0], filesize-matched=[No], filesize-failure=[0], get-checksum=[No], verify-checksum=[No], file-checksum=[-], expected-checksum=[-], checksum-matched=[No], checksum-failure=[0], err=0 [PnP Running Config Upgrade Service done via backup successfully.], (elapsed-time=0 sec)"

reg = r"([\w+\-]+)\=\[([^\[\]]+)\]"


all = re.findall(reg, s)

data = {}

for a in all:
    if len(a) == 2:
        data[a[0]] = a[1]

print(data)
