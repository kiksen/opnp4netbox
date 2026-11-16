import subprocess
from pathlib import Path

import typer
from async_typer import AsyncTyper
from netboxcustom.netboxcustom_async import AsyncNetboxCustom
from rich.console import Console
from rich.table import Table
from sqlalchemy import select

from opnp4nb import constants as C
from opnp4nb import database
from opnp4nb.config import config
from opnp4nb.crud import base as B
from opnp4nb.crud import flow as FL
from opnp4nb.crud import model_type as MT
from opnp4nb.crud import user as U
from opnp4nb.database import get_db_cli
from opnp4nb.exceptions import AlreadyExistsError, ChangeError, NotFoundError
from opnp4nb.helper.password import PasswordHash
from opnp4nb.models import database_models as D
from opnp4nb.models import pydantic_models as P
from opnp4nb.netbox.netbox_adapter import NetBoxAdapter

app = AsyncTyper(no_args_is_help=True)
user_app = AsyncTyper(no_args_is_help=True)
app.add_typer(user_app, name="user")
console = Console()

BACKEND_ROOT = Path(__file__).resolve().parent.parent


def _run_alembic(*args: str) -> None:
    subprocess.run(["uv", "run", "alembic", *args], cwd=BACKEND_ROOT, check=True)


def _parse_role(role: str) -> C.UserRoles:
    match = next((r for r in C.UserRoles if r.name.lower() == role.lower()), None)
    if match is None:
        raise KeyError(role)
    return match


async def _get_device_by_serial(db, serial: str) -> D.Device:
    """Load the device with this serial number or exit with an error message."""
    result = await db.execute(select(D.Device).where(D.Device.serial_number == serial))
    devices = result.scalars().all()

    if not devices:
        typer.echo(f"Error: Device with serial number '{serial}' not found")
        raise typer.Exit(code=1)
    if len(devices) > 1:
        udis = ", ".join(d.udi for d in devices)
        typer.echo(f"Error: Serial number '{serial}' is not unique: {udis}")
        raise typer.Exit(code=1)
    return devices[0]


@app.async_command()
async def users():
    """Show all users as a table."""
    async with get_db_cli() as db:
        users = await U.get_all_users(db)

        table = Table(title="Users")
        table.add_column("ID", style="cyan")
        table.add_column("Name")
        table.add_column("Email")
        table.add_column("Type")
        table.add_column("Role")
        table.add_column("Sites")
        table.add_column("Last Seen")

        for user in users:
            sites = ", ".join(s.slug for s in user.sites)
            role_name = user.role.role.value if user.role else "-"
            table.add_row(
                str(user.id),
                user.name,
                user.preferred_username,
                user.user_type.value,
                role_name,
                sites,
                str(user.last_seen),
            )

        console.print(table)


@app.async_command()
async def sites():
    """Show all sites as a table."""
    from opnp4nb.crud import site as S

    async with get_db_cli() as db:
        all_sites = await S.get_sites_all(db)

    table = Table(title="Sites")
    table.add_column("ID", style="cyan")
    table.add_column("Slug")
    table.add_column("Name")
    table.add_column("Display")
    table.add_column("Description")

    for s in all_sites:
        table.add_row(
            str(s.id),
            s.slug,
            s.name or "-",
            s.display or "-",
            s.description or "-",
        )

    console.print(table)


@app.async_command()
async def roles():
    """Show all available roles."""
    table = Table(title="Roles")
    table.add_column("Role", style="cyan")

    for r in C.UserRoles:
        table.add_row(r.value)

    console.print(table)


@app.async_command()
async def syncdt():
    """Run the device type sync against NetBox and show its local results."""
    from opnp4nb.exceptions import UnreachbleError

    try:
        async with AsyncNetboxCustom(config.NETBOX.ENDPOINT, config.NETBOX.TOKEN) as nb:
            async with get_db_cli() as db:
                model_types = await MT.sync_model_types(
                    db, NetBoxAdapter(nb), verbose=True
                )
    except UnreachbleError as e:
        typer.echo(f"Device type sync failed: {e}", err=True)
        raise typer.Exit(code=1) from e

    table = Table(title="Device types after NetBox sync")
    table.add_column("Device type", style="cyan")
    table.add_column("NetBox")
    table.add_column("Firmware filename")
    table.add_column("Firmware version")
    table.add_column("Platform")
    table.add_column("Flash")
    table.add_column("Error", style="red")
    table.add_column("Synced at")

    for model_type in model_types:
        table.add_row(
            model_type.name,
            "yes" if model_type.in_netbox else "no",
            model_type.firmware_filename or "-",
            model_type.firmware_version or "-",
            model_type.platform or "-",
            model_type.flash or "-",
            model_type.error or "-",
            model_type.synced_at.isoformat() if model_type.synced_at else "-",
        )

    console.print(table)


@app.async_command()
async def site(email: str, action: str, site: str):
    """Add or remove a site from a user. Action: add | remove.
    e.g. manager change alice@foo.bar add Boston
         manager change alice@foo.bar remove NewYork
    """

    async with get_db_cli() as db:
        try:
            user = await B.get_userX(db, email, B.GetUserType.preferred_username)
            if action == "add":
                await U.assign_user_to_site(db, user.id, site)
                typer.echo(f"Added '{site}' to {email}")
            elif action == "remove":
                await U.remove_site_from_user(db, user.id, site)
                typer.echo(f"Removed '{site}' from {email}")
            else:
                typer.echo(f"Unknown action '{action}'. Use 'add' or 'remove'.")
                raise typer.Exit(code=1)
        except (NotFoundError, ChangeError) as e:
            typer.echo(f"Error: {e.message}")
            raise typer.Exit(code=1)


@app.async_command()
async def role(email: str, role: str):
    """Set a user's role.
    e.g. manager role alice@foo.bar Admin
         manager role alice@foo.bar NoPermission
    """

    async with get_db_cli() as db:
        try:
            try:
                role_enum = _parse_role(role)
            except KeyError:
                typer.echo(
                    f"Unknown role '{role}'. Available: {[r.value for r in C.UserRoles]}"
                )
                raise typer.Exit(code=1)
            user = await B.get_userX(db, email, B.GetUserType.preferred_username)
            await U.set_user_role(db, user, role_enum)
            typer.echo(f"Set role of {email} to '{role}'")
        except (NotFoundError, ChangeError) as e:
            typer.echo(f"Error: {e.message}")
            raise typer.Exit(code=1)


@app.async_command()
async def flow(serial: str, flow: str):
    """Create a flow for a device (replaces its current flow).
    Step parameters come from DEFAULT_FLOW_PARAMS in opnp4nb/crud/flow.py.
    e.g. manager flow REMOVED_SECRET_26 DAY0
         manager flow REMOVED_SECRET_26 netbox_config
    """

    try:
        flow_enum = FL.parse_flow(flow)
    except NotFoundError as e:
        typer.echo(f"Error: {e.message}")
        raise typer.Exit(code=1)

    async with get_db_cli() as db:
        device = await _get_device_by_serial(db, serial)

        if device.work_status == C.PnpWorkStatus.WORKING:
            typer.echo(f"Warning: device is still working on '{device.work}'")
        if device.flow_run and device.flow_run.status == C.FlowStatus.RUNNING:
            typer.echo(f"Warning: replacing running flow '{device.flow_run.name}'")

        run = await FL.set_device_flow(db, device, flow_enum, force=True)

        table = Table(title=f"{serial}: flow {run.name} ({run.status.value})")
        table.add_column("Pos", style="cyan")
        table.add_column("Work")
        table.add_column("Status")
        table.add_column("Parameters")
        for e in run.entries:
            table.add_row(
                str(e.position), e.work.value, e.status.value, str(e.parameters or "-")
            )
        console.print(table)


@user_app.async_command()
async def add(email: str, password: str, role: str):
    """Add a new local user.
    e.g. manager user add test@test.de Hallo admin
         manager user add alice@example.com Secret123 NetboxConfig
    """

    async with get_db_cli() as db:
        try:
            try:
                role_enum = _parse_role(role)
            except KeyError:
                typer.echo(
                    f"Unknown role '{role}'. Available: {[r.value for r in C.UserRoles]}"
                )
                raise typer.Exit(code=1)

            new_user = P.NewUser(
                preferred_username=email,
                password_clear=password,
                name=email,
                role=role_enum,
            )
            user = await U.create_local_user(db, new_user)
            typer.echo(f"Created user '{user.preferred_username}' with role '{role}'")
        except AlreadyExistsError as e:
            typer.echo(f"Error: {e.message}")
            raise typer.Exit(code=1)


@user_app.async_command()
async def pw(email: str, password: str):
    """Change a local user's password.
    e.g. manager user pw test@test.de NeuesPasswort
    """

    async with get_db_cli() as db:
        try:
            user = await B.get_userX(db, email, B.GetUserType.preferred_username)
            user.password_hash = PasswordHash.hash_password(password)
            await db.commit()
            typer.echo(f"Password changed for '{email}'")
        except NotFoundError as e:
            typer.echo(f"Error: {e.message}")
            raise typer.Exit(code=1)


@user_app.async_command()
async def remove(email: str):
    """Remove a local user.
    e.g. manager user remove test@test.de
    """

    async with get_db_cli() as db:
        try:
            user = await B.get_userX(db, email, B.GetUserType.preferred_username)
            await db.delete(user)
            await db.commit()
            typer.echo(f"Removed user '{email}'")
        except NotFoundError as e:
            typer.echo(f"Error: {e.message}")
            raise typer.Exit(code=1)


@app.async_command()
async def dropdatabase(
    yes: bool = typer.Option(False, "--yes", "-y", help="Skip confirmation prompt"),
):
    """Drop all tables, re-run Alembic migrations from scratch, and reseed defaults."""
    if not yes:
        typer.confirm("This will delete ALL data. Continue?", abort=True)

    async with get_db_cli() as db:
        await database.reset_database(database.engine)

    _run_alembic("upgrade", "head")

    async with get_db_cli() as db:
        await database.seed_defaults(db)
        await database.create_initial_admin(db)

    typer.echo("Database dropped, migrated, and reseeded.")


def main():
    app()


if __name__ == "__main__":
    main()
