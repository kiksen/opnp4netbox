import asyncio

from opnp4nb import constants as C
from opnp4nb.crud import device as crud
from opnp4nb.database import get_db_cli
from opnp4nb.models import database_models as D


async def main():
    async with get_db_cli() as db:
        for i in range(1, 51):
            sn = f"DUMMY{i:05d}"
            device = D.Device(
                udi=f"PID:C9300-48P,VID:V01,SN:{sn}",
                serial_number=sn,
                model_type="C9300-48P",
                hostname=f"dummy-switch-{i:05d}",
                ip_address=f"10.99.{i // 256}.{i % 256}",
                work=C.PnpWork.BACKOFF,
                work_status=C.PnpWorkStatus.WAITING,
            )
            added = await crud.create_device_if_needed(db, device)
            print(f"[{i:02d}/50] OK: {added.udi}")

    print("Done.")


if __name__ == "__main__":
    asyncio.run(main())
