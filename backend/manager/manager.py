import typer
from rich.console import Console
from rich.table import Table

from opnp4nb import constants as C
from opnp4nb.crud import base as B
from opnp4nb.crud import user as U
from opnp4nb.database import LocalSession
from opnp4nb.exceptions import ChangeError, NotFoundError

app = typer.Typer(no_args_is_help=True)
console = Console()


@app.command()
def show():
    """Show all users as a table."""
    db = LocalSession()
    try:
        users = U.get_all_users(db)
    finally:
        db.close()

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


@app.command()
def sites():
    """Show all sites as a table."""
    from opnp4nb.crud import site as S

    db = LocalSession()
    try:
        all_sites = S.get_sites_all(db)
    finally:
        db.close()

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


@app.command()
def change(email: str, action: str, site: str):
    """Add or remove a site from a user. Action: add | remove.
    e.g. manager change alice@foo.bar add Boston
         manager change alice@foo.bar remove NewYork
    """
    db = LocalSession()
    try:
        user = B.get_userX(db, email, B.GetUserType.preferred_username)
        if action == "add":
            U.assign_user_to_site(db, user.id, site)
            typer.echo(f"Added '{site}' to {email}")
        elif action == "remove":
            U.remove_site_from_user(db, user.id, site)
            typer.echo(f"Removed '{site}' from {email}")
        else:
            typer.echo(f"Unknown action '{action}'. Use 'add' or 'remove'.")
            raise typer.Exit(code=1)
    except (NotFoundError, ChangeError) as e:
        typer.echo(f"Error: {e.message}")
        raise typer.Exit(code=1)
    finally:
        db.close()


@app.command()
def role(email: str, role: str):
    """Set a user's role.
    e.g. manager role alice@foo.bar Admin
         manager role alice@foo.bar NoPermission
    """
    db = LocalSession()
    try:
        try:
            role_enum = C.UserRoles[role]
        except KeyError:
            typer.echo(f"Unknown role '{role}'. Available: {[r.value for r in C.UserRoles]}")
            raise typer.Exit(code=1)
        user = B.get_userX(db, email, B.GetUserType.preferred_username)
        U.set_user_role(db, user, role_enum)
        typer.echo(f"Set role of {email} to '{role}'")
    except (NotFoundError, ChangeError) as e:
        typer.echo(f"Error: {e.message}")
        raise typer.Exit(code=1)
    finally:
        db.close()


if __name__ == "__main__":
    app()


def main():
    app()
