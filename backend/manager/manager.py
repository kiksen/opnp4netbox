import typer
from rich.console import Console
from rich.table import Table

from opnp4nb.crud import base as B
from opnp4nb.crud import user as U
from opnp4nb.database import LocalSession
from opnp4nb.exceptions import ChangeError, NotFoundError

app = typer.Typer()
console = Console()


@app.command()
def show():
    """Show all users as a Rich table."""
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
def change(email: str, action: str, site: str):
    """Add or remove a site from a user. Action: add | remove"""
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


if __name__ == "__main__":
    app()


def main():
    app()
