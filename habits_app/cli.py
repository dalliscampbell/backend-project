import click

from .extensions import db
from .models import User

ALLOWED_ROLES = {"user", "admin"}


@click.command("set-role")
@click.argument("email")
@click.argument("role")
def set_role(email, role):
    """Set a user's role directly in the database (admin or user)."""
    role = role.strip().lower()
    if role not in ALLOWED_ROLES:
        raise click.ClickException("Role must be one of: admin, user.")

    user = User.query.filter_by(email=email.strip().lower()).first()
    if user is None:
        raise click.ClickException(f"No user with email {email}.")

    user.role = role
    db.session.commit()
    click.echo(f"{user.email} is now '{user.role}'.")
