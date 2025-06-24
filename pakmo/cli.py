# pakmo/cli.py
import click
from flask.cli import with_appcontext
from werkzeug.security import generate_password_hash

# Direct imports, assuming cli.py is part of the 'pakmo' package
# and db, User, Department are available in pakmo/__init__.py or pakmo/models.py
from . import db
from .models import User, Department, MessageTemplate # Added MessageTemplate
from flask_babel import gettext as _ # For CLI messages

@click.command('create-admin')
@click.argument('email')
@click.argument('first_name')
@click.argument('last_name')
@click.argument('password')
@click.option('--department_name', default='Administration', show_default=True, help=_('Name of the department for the admin. It will be created if it doesn''t exist.'))
@with_appcontext # Ensures app context is active, so db operations work
def create_admin_command(email, first_name, last_name, password, department_name):
    """Creates a new admin user and their department if it doesn't exist."""

    normalized_email = email.lower().strip()
    if User.query.filter_by(email=normalized_email).first():
        click.echo(click.style(_("Error: User with email %(email)s already exists.") % {'email': normalized_email}, fg='red'))
        return

    department = Department.query.filter_by(name=department_name).first()
    if not department:
        department = Department(name=department_name)
        db.session.add(department)
        # We don't commit here; will commit with the user or rely on user's cascade if dept is new.
        # For clarity and to ensure department exists for user assignment if it's new,
        # it's often better to add and flush, or commit if not in a larger transaction.
        # However, assigning the object 'department' to 'admin_user.department'
        # should handle the relationship correctly even if department is transient,
        # and it will be committed along with the user.
        click.echo(click.style(_("Department '%(name)s' will be created.") % {'name': department_name}, fg='yellow'))

    hashed_password = generate_password_hash(password, method='pbkdf2:sha256')

    # Normalize names
    normalized_first_name = first_name.strip()
    normalized_last_name = last_name.strip() if last_name else None

    if not normalized_first_name:
        click.echo(click.style(_("Error: First name cannot be empty."), fg='red'))
        return

    admin_user = User(
        email=normalized_email,
        first_name=normalized_first_name,
        last_name=normalized_last_name, # Will be None if last_name was empty or None
        password_hash=hashed_password,
        role='Admin', # Ensure 'Admin' is a recognized and valid role string
        department=department # Assign the department object
    )
    db.session.add(admin_user)

    try:
        db.session.commit()
        # If department was new, it gets committed here along with the user.
        # Accessing department.name after commit is safe.
        click.echo(click.style(_("Admin user %(full_name)s (%(email)s) created successfully in department '%(dept_name)s'.") % {
            'full_name': f"{admin_user.first_name} {admin_user.last_name or ''}".strip(),
            'email': admin_user.email,
            'dept_name': department.name
        }, fg='green'))
    except Exception as e:
        db.session.rollback()
        click.echo(click.style(_("Error creating admin user: %(error)s") % {'error': str(e)}, fg='red'))
        # If the error was due to department creation (e.g. unique constraint if fetched then created by race condition)
        # this rollback handles it.

# Function to register this command with the Flask app
def register_cli_commands(app):
    app.cli.add_command(create_admin_command)
    # The seed_message_templates_command will be created by importing from utils
    # app.cli.add_command(seed_message_templates_command) # Remove direct definition if any, or ensure it's the one from utils

    # Import and register the command from seed_data.py
    # Ensure this file (cli.py) is where commands are meant to be registered,
    # or adjust to register in app factory (__init__.py)
    from .utils.seed_data import register_cli_commands as register_seed_commands
    register_seed_commands(app) # This will add the 'seed-templates' command defined in seed_data.py
    # Add other commands here if any
    # Example: app.cli.add_command(another_command)

# The specific seed-message-templates command is now defined in pakmo/utils/seed_data.py
# and registered via its own register_cli_commands function.
# This keeps the actual seeding logic and data separate.
# If there was an old seed_message_templates_command here, it's effectively replaced by the one from seed_data.py
# as long as the registration in the app factory or here points to the correct one.

# For clarity, I am removing the old `seed_message_templates_command` from this file
# as its functionality is now in `pakmo/utils/seed_data.py` and registered from there.
# The `register_cli_commands` function in *this* file (`cli.py`) should either
# call the registration from `seed_data.py` or the app factory should call both.
# I'll assume the app factory (`pakmo/__init__.py`) handles calling `register_cli_commands` from this `cli.py`
# and I'll make `pakmo.utils.seed_data.register_cli_commands` register its own command.
# Then, the app factory needs to call both.

# Simpler: Let this file's `register_cli_commands` also register the one from seed_data.

# No, the `pakmo/utils/seed_data.py` already has `register_cli_commands(app)`.
# So, the main `pakmo/__init__.py` create_app() function should call:
# from . import cli as main_cli
# main_cli.register_cli_commands(app)
# from .utils import seed_data as seed_data_utils
# seed_data_utils.register_cli_commands(app)

# Let's modify this file (cli.py) to be the central point for registering commands *defined in this file*,
# and ensure the command from seed_data.py is registered separately in the app factory.
# So, `seed_message_templates_command` defined below will be removed.
# The `register_cli_commands` in this file will only register `create_admin_command`.
# The `seed-templates` command will be registered via `pakmo.utils.seed_data.register_cli_commands(app)`
# called from `pakmo/__init__.py`.

# Remove the old seed_message_templates_command from cli.py
# @click.command('seed-message-templates')
# @with_appcontext
# def seed_message_templates_command():
# ... old implementation ...

# --- Backup and Restore Commands ---
import os
import tarfile
import tempfile
import datetime
import subprocess
from flask import current_app
from urllib.parse import urlparse

@click.group('backup-restore')
def backup_restore_group():
    """Manages backup and restore operations."""
    pass

from .backup_utils import perform_backup # Import the refactored logic
import shutil # For moving file

@backup_restore_group.command('backup')
@with_appcontext
def backup_command():
    """Creates a backup of the database and uploaded files on the server."""
    backup_folder_server = current_app.config.get('BACKUP_FOLDER')
    upload_folder_path = current_app.config.get('UPLOAD_FOLDER')
    db_uri = current_app.config.get('SQLALCHEMY_DATABASE_URI')

    if not backup_folder_server:
        click.echo(click.style(_("Error: BACKUP_FOLDER is not configured in the application."), fg='red'))
        return

    # Ensure server backup folder exists
    if not os.path.exists(backup_folder_server):
        try:
            os.makedirs(backup_folder_server)
            click.echo(click.style(_("Created server backup folder: %(path)s") % {'path': backup_folder_server}, fg='blue'))
        except OSError as e:
            click.echo(click.style(_("Error: Could not create server backup folder at %(path)s: %(error)s") % {'path': backup_folder_server, 'error': str(e)}, fg='red'))
            return

    click.echo(_("Starting server-side backup process..."))

    # Use a temporary directory for staging the backup components
    # The perform_backup function will create its final archive also within a temporary directory it manages (or is given)
    # Here, we let perform_backup create its archive in a true temp dir, then move it.

    try:
        with tempfile.TemporaryDirectory() as temp_processing_dir:
            # Resolve SQLite path to be absolute if necessary, for perform_backup
            # This is important as perform_backup might not have app_context by default
            # if called from elsewhere, though here it does via @with_appcontext.
            # The CLI command is the primary user of perform_backup that expects server paths.

            # db_uri is already available. perform_backup handles SQLite path resolution using current_app if available.
            # No special handling needed here for db_uri before passing to perform_backup,
            # as we are in app_context.

            click.echo(_("Invoking core backup logic..."))
            # perform_backup will create its final .tar.gz inside temp_processing_dir
            temp_backup_archive_path = perform_backup(
                db_uri_str=db_uri,
                upload_folder_path=upload_folder_path,
                output_dir_temp=temp_processing_dir # The final archive will be named and placed here by perform_backup
            )

            # The filename is determined by perform_backup, e.g., pakmo_backup_TIMESTAMP.tar.gz
            final_backup_filename = os.path.basename(temp_backup_archive_path)
            final_server_backup_path = os.path.join(backup_folder_server, final_backup_filename)

            # Move the generated backup archive from the temp_processing_dir to the final server backup folder
            shutil.move(temp_backup_archive_path, final_server_backup_path)

            click.echo(click.style(_("Server-side backup created successfully: %(path)s") % {'path': final_server_backup_path}, fg='green'))

    except Exception as e: # This except now correctly corresponds to the try block above
        # current_app.logger.error(f"CLI Backup failed: {e}", exc_info=True) # If logger is configured
        click.echo(click.style(_("CLI Backup failed: %(error)s") % {'error': str(e)}, fg='red'))

from .backup_utils import perform_restore # Import the refactored logic

@backup_restore_group.command('restore')
@click.argument('backup_file_path', type=click.Path(exists=True, dir_okay=False, resolve_path=True))
@click.option('--yes', is_flag=True, callback=lambda ctx, param, value: value if value else None, help=_('Skip confirmation prompt. Use with caution.'))
@with_appcontext
def restore_command(backup_file_path, yes):
    """Restores the database and uploaded files from a backup file on the server."""
    upload_folder_target = current_app.config.get('UPLOAD_FOLDER')
    db_uri_target = current_app.config.get('SQLALCHEMY_DATABASE_URI')

    if not yes:
        if not click.confirm(click.style(_("WARNING: This will overwrite existing data. Are you sure you want to restore from %(path)s?") % {'path': backup_file_path}, fg='yellow'), abort=True):
            return
    else:
        click.echo(click.style(_("Restore initiated with --yes flag, proceeding without interactive confirmation."), fg='magenta'))

    click.echo(_("Starting restore process from server file: %(path)s...") % {'path': backup_file_path})

    try:
        # Ensure the backup_file_path is absolute for perform_restore if it isn't already
        abs_backup_filepath = os.path.abspath(backup_file_path)
        if not os.path.exists(abs_backup_filepath):
             click.echo(click.style(_("Error: Backup file not found at resolved path: %(path)s") % {'path': abs_backup_filepath}, fg='red'))
             return

        click.echo(_("Invoking core restore logic..."))
        success = perform_restore(
            backup_filepath_param=abs_backup_filepath,
            db_uri_str=db_uri_target,
            upload_folder_path=upload_folder_target
        )

        if success:
            click.echo(click.style(_("Restore from server file completed successfully."), fg='green'))
        else:
            # perform_restore should raise an exception on failure, so this else might not be hit.
            # However, if it returns False for some reason:
            click.echo(click.style(_("Core restore logic indicated failure without an exception."), fg='red'))

    except Exception as e:
        # current_app.logger.error(f"CLI Restore failed: {e}", exc_info=True) # If logger is configured
        click.echo(click.style(_("CLI Restore failed: %(error)s") % {'error': str(e)}, fg='red'))


def register_cli_commands(app):
    app.cli.add_command(create_admin_command)
    # The seed_message_templates_command is registered via pakmo.utils.seed_data.register_cli_commands

    app.cli.add_command(backup_restore_group) # Register the group
