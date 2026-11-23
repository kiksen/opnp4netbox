import asyncio

import typer
from netboxcustom.exceptions import (
    NetboxCustomConnectionError,
    NetboxCustomLookupError,
    NetboxScopeTypeNotFound,
)
from netboxcustom.netboxcustom_async import AsyncNetboxCustom
from rich.console import Console

from opnp4nb.config import config

app = typer.Typer(no_args_is_help=True)
console = Console()


@app.command()
def lookup(
    ip: str = typer.Option(
        ..., "--ip", help="IP-Adresse, die in NetBox aufgelöst wird"
    ),
):
    """Löst eine IP-Adresse gegen NetBox auf und gibt Site und Subnetz(e) aus."""
    asyncio.run(_lookup(ip))


async def _lookup(ip: str) -> None:
    async with AsyncNetboxCustom(config.NETBOX.ENDPOINT, config.NETBOX.TOKEN) as nb:
        try:
            result = await nb.lookup_site_by_ip_full(
                device_ip=ip,
                api_filter=config.NETBOX.SITE_PREFIX_FILTER or None,
            )
            console.print(f"[bold]IP:[/bold]     {ip}")
            console.print(f"[bold]Site:[/bold]   {result.site_slug}")
            console.print(f"[bold]Subnet:[/bold] {result.subnet}")
            subnet_list = getattr(result, "subnet_list", None)
            if subnet_list:
                console.print("[bold]Subnets:[/bold]")
                for s in subnet_list:
                    console.print(f"  - {s}")
        except NetboxCustomConnectionError as e:
            console.print(f"[red]Verbindungsfehler:[/red] {e}")
            raise typer.Exit(code=1)
        except (NetboxCustomLookupError, NetboxScopeTypeNotFound) as e:
            console.print(f"[red]Lookup-Fehler:[/red] {e}")
            raise typer.Exit(code=1)


def main() -> None:
    app()


if __name__ == "__main__":
    main()
