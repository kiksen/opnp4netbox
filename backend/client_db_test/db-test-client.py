import asyncio

from rich import print as print

from opnp4nb import constants as C
from opnp4nb.crud import base as B
from opnp4nb.crud import device as device_crud
from opnp4nb.crud import site as site_crud
from opnp4nb.database import get_db_cli
from opnp4nb.exceptions import NotFoundError
from opnp4nb.models import database_models as D

SITE_SLUG = "gulli"

GERMAN_FIRST_NAMES = [
    "Anna",
    "Bernd",
    "Claudia",
    "Dieter",
    "Erika",
    "Frank",
    "Gisela",
    "Hans",
    "Ingrid",
    "Juergen",
    "Karin",
    "Lukas",
    "Martina",
    "Niklas",
    "Olga",
]


async def get_or_create_site(db, slug: str) -> D.Site:
    try:
        return await B.get_site(db, slug, detailed_message="db-test-client")
    except NotFoundError:
        site = D.Site(slug=slug, name=slug, display=slug)
        await site_crud.create_site(db, site)
        return await B.get_site(db, slug, detailed_message="db-test-client")


async def databaseZeug():
    async with get_db_cli() as db:
        site = await get_or_create_site(db, SITE_SLUG)

        for i, firstname in enumerate(GERMAN_FIRST_NAMES, start=1):
            letter = chr(ord("a") + i - 1)
            hostname = f"{i:02d}{letter}-{firstname}"
            sn = f"GULLI{i:05d}"

            device = D.Device(
                udi=f"PID:C9300-48P,VID:V01,SN:{sn}",
                serial_number=sn,
                model_type="C9300-48P",
                hostname=hostname,
                ip_address=f"10.1.1.{i}",
                site=site,
                work=C.PnpWork.BACKOFF,
                work_status=C.PnpWorkStatus.WAITING,
            )
            added = await device_crud.create_device_if_needed(db, device)
            print(
                f"[{i:02d}/{len(GERMAN_FIRST_NAMES):02d}] OK: "
                f"{added.hostname} ({added.ip_address}) @ {site.slug}"
            )

    print("Done.")


async def main():
    await databaseZeug()


if __name__ == "__main__":
    asyncio.run(main())
