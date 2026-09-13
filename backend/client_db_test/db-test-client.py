import asyncio

from rich import print as print

from opnp4nb import constants as C
from opnp4nb.crud import base as B
from opnp4nb.crud import device as device_crud
from opnp4nb.crud import site as site_crud
from opnp4nb.database import get_db_cli
from opnp4nb.exceptions import NotFoundError
from opnp4nb.models import database_models as D

GULLI_FIRST_NAMES = [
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

BONN_FIRST_NAMES = [
    "Petra",
    "Stefan",
    "Ulrike",
    "Volker",
    "Wolfgang",
]

SITE_CONFIGS = [
    {
        "slug": "gulli",
        "serial_prefix": "GULLI",
        "ip_prefix": "10.1.1.",
        "names": GULLI_FIRST_NAMES,
    },
    {
        "slug": "bonn",
        "serial_prefix": "BONN",
        "ip_prefix": "10.1.2.",
        "names": BONN_FIRST_NAMES,
    },
]


async def get_or_create_site(db, slug: str) -> D.Site:
    try:
        return await B.get_site(db, slug, detailed_message="db-test-client")
    except NotFoundError:
        site = D.Site(slug=slug, name=slug, display=slug)
        await site_crud.create_site(db, site)
        return await B.get_site(db, slug, detailed_message="db-test-client")


async def create_devices_for_site(
    db, site: D.Site, serial_prefix: str, ip_prefix: str, names: list[str]
) -> None:
    for i, firstname in enumerate(names, start=1):
        letter = chr(ord("a") + i - 1)
        hostname = f"{i:02d}{letter}-{firstname}"
        sn = f"{serial_prefix}{i:05d}"

        device = D.Device(
            udi=f"PID:C9300-48P,VID:V01,SN:{sn}",
            serial_number=sn,
            model_type="C9300-48P",
            hostname=hostname,
            ip_address=f"{ip_prefix}{i}",
            site=site,
            work=C.PnpWork.BACKOFF,
            work_status=C.PnpWorkStatus.WAITING,
        )
        added = await device_crud.create_device_if_needed(db, device)
        print(
            f"[{i:02d}/{len(names):02d}] OK: "
            f"{added.hostname} ({added.ip_address}) @ {site.slug}"
        )


async def databaseZeug():
    async with get_db_cli() as db:
        for config in SITE_CONFIGS:
            site = await get_or_create_site(db, config["slug"])
            await create_devices_for_site(
                db,
                site,
                config["serial_prefix"],
                config["ip_prefix"],
                config["names"],
            )

    print("Done.")


async def main():
    await databaseZeug()


if __name__ == "__main__":
    asyncio.run(main())
