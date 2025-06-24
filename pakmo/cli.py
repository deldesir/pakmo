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

@backup_restore_group.command('backup')
@with_appcontext
def backup_command():
    """Creates a backup of the database and uploaded files."""
    backup_folder = current_app.config.get('BACKUP_FOLDER')
    upload_folder = current_app.config.get('UPLOAD_FOLDER')
    db_uri = current_app.config.get('SQLALCHEMY_DATABASE_URI')

    if not backup_folder:
        click.echo(click.style(_("Error: BACKUP_FOLDER is not configured."), fg='red'))
        return
    if not os.path.exists(backup_folder):
        try:
            os.makedirs(backup_folder)
        except OSError as e:
            click.echo(click.style(_("Error: Could not create backup folder at %(path)s: %(error)s") % {'path': backup_folder, 'error': str(e)}, fg='red'))
            return

    timestamp = datetime.datetime.now().strftime("%Y%m%d%H%M%S")
    backup_filename = f"pakmo_backup_{timestamp}.tar.gz"
    backup_filepath = os.path.join(backup_folder, backup_filename)

    db_backup_path = None
    uploads_archive_path = None

    with tempfile.TemporaryDirectory() as temp_dir:
        try:
            # Backup Database
            parsed_uri = urlparse(db_uri)
            db_type = parsed_uri.scheme
            click.echo(_("Backing up database (%(type)s)...") % {'type': db_type})

            if db_type.startswith('postgresql'):
                db_backup_filename = "db_dump.sql"
                db_backup_path = os.path.join(temp_dir, db_backup_filename)

                # Construct pg_dump command
                # Assumes pg_dump is in PATH or Docker handles it
                # For Docker, this command would ideally be executed inside the db container
                # This implementation assumes direct execution capability or that `flask backup` is run inside a container with access.

                pg_user = parsed_uri.username
                pg_password = parsed_uri.password
                pg_host = parsed_uri.hostname
                pg_port = parsed_uri.port
                pg_dbname = parsed_uri.path.lstrip('/')

                # Check if running inside Docker by looking for /.dockerenv
                # This is a common way to detect Docker, but not foolproof.
                # A more robust way would be an environment variable set in Dockerfile.
                is_docker = os.path.exists('/.dockerenv')

                if is_docker:
                     # If inside app container, and db is another service (e.g., 'db')
                    # We need to execute pg_dump on the 'db' service.
                    # This requires docker-compose exec capability from within the script,
                    # or this script to be run via `docker-compose exec app flask backup-restore backup`.
                    # For simplicity, we'll assume this script is run in an environment
                    # where it can connect to the DB or that pg_dump is available and configured.
                    # A more complex solution might involve `subprocess.run(['docker-compose', 'exec', '-T', 'db', 'pg_dump', ...])`
                    # but that adds a dependency on docker-compose being available to the script.
                    # For now, let's assume direct pg_dump access or that this command is run via `docker-compose exec app ...`
                    # which can then connect to the `db` service if `pg_dump` client tools are installed in `app`.

                    # The simplest approach if `pg_dump` is in the app container and can reach the DB:
                    cmd = [
                        'pg_dump',
                        '--dbname=' + db_uri, # pg_dump can take the full URI
                        '-f', db_backup_path,
                        '--no-owner', # Avoid ownership issues on restore
                        '--no-privileges' # Avoid privilege issues on restore
                    ]
                    # Set PGPASSWORD if not in URI (though it should be for SQLAlchemy)
                    env = os.environ.copy()
                    if pg_password:
                         env['PGPASSWORD'] = pg_password

                    click.echo(_("Attempting PostgreSQL backup using pg_dump (assuming network access to DB)..."))
                    process = subprocess.run(cmd, env=env, capture_output=True, text=True)
                    if process.returncode != 0:
                        click.echo(click.style(_("Error during pg_dump: %(stderr)s") % {'stderr': process.stderr}, fg='red'))
                        raise Exception("pg_dump failed")
                else: # Local PostgreSQL
                    cmd = ['pg_dump']
                    if pg_user: cmd.extend(['-U', pg_user])
                    if pg_host: cmd.extend(['-h', pg_host])
                    if pg_port: cmd.extend(['-p', str(pg_port)])
                    cmd.extend(['-f', db_backup_path, pg_dbname, '--no-owner', '--no-privileges'])

                    env = os.environ.copy()
                    if pg_password:
                        env['PGPASSWORD'] = pg_password

                    click.echo(_("Attempting local PostgreSQL backup using pg_dump..."))
                    process = subprocess.run(cmd, env=env, capture_output=True, text=True)
                    if process.returncode != 0:
                        click.echo(click.style(_("Error during local pg_dump: %(stderr)s") % {'stderr': process.stderr}, fg='red'))
                        raise Exception("pg_dump failed")

                click.echo(click.style(_("Database backup successful: %(path)s") % {'path': db_backup_path}, fg='green'))

            elif db_type == 'sqlite':
                db_path = parsed_uri.path.lstrip('/') # Path to SQLite file
                if not os.path.isabs(db_path): # If relative, it's usually relative to instance_path
                    db_path = os.path.join(current_app.instance_path, db_path)

                if not os.path.exists(db_path):
                    click.echo(click.style(_("Error: SQLite database file not found at %(path)s") % {'path': db_path}, fg='red'))
                    raise Exception("SQLite file not found")

                db_backup_filename = os.path.basename(db_path)
                db_backup_path = os.path.join(temp_dir, db_backup_filename)
                import shutil
                shutil.copy2(db_path, db_backup_path)
                click.echo(click.style(_("SQLite database copied: %(path)s") % {'path': db_backup_path}, fg='green'))
            else:
                click.echo(click.style(_("Error: Unsupported database type for backup: %(type)s") % {'type': db_type}, fg='red'))
                return

            # Archive Uploads
            if upload_folder and os.path.exists(upload_folder) and os.listdir(upload_folder):
                click.echo(_("Archiving uploads folder: %(path)s") % {'path': upload_folder})
                uploads_archive_filename = "uploads.tar.gz"
                uploads_archive_path = os.path.join(temp_dir, uploads_archive_filename)
                with tarfile.open(uploads_archive_path, "w:gz") as tar:
                    tar.add(upload_folder, arcname=os.path.basename(upload_folder))
                click.echo(click.style(_("Uploads archived: %(path)s") % {'path': uploads_archive_path}, fg='green'))
            else:
                click.echo(_("Uploads folder is empty or does not exist. Skipping uploads backup."))

            # Create Final Backup Archive
            click.echo(_("Creating final backup archive: %(path)s") % {'path': backup_filepath})
            with tarfile.open(backup_filepath, "w:gz") as tar:
                if db_backup_path and os.path.exists(db_backup_path):
                    tar.add(db_backup_path, arcname=os.path.basename(db_backup_path))
                if uploads_archive_path and os.path.exists(uploads_archive_path):
                    tar.add(uploads_archive_path, arcname=os.path.basename(uploads_archive_path))

            click.echo(click.style(_("Backup created successfully: %(path)s") % {'path': backup_filepath}, fg='green'))

        except Exception as e:
            click.echo(click.style(_("Backup failed: %(error)s") % {'error': str(e)}, fg='red'))
            # Clean up partial backup file if it exists
            if os.path.exists(backup_filepath):
                os.remove(backup_filepath)
        finally:
            # temp_dir and its contents are automatically removed
            pass

# Placeholder for restore command
@backup_restore_group.command('restore')
@click.argument('backup_file_path', type=click.Path(exists=True, dir_okay=False, resolve_path=True))
@click.option('--yes', is_flag=True, callback=lambda ctx, param, value: value if value else None, help=_('Skip confirmation prompt. Use with caution.'))
@with_appcontext
def restore_command(backup_file_path, yes):
    """Restores the database and uploaded files from a backup."""
    upload_folder = current_app.config.get('UPLOAD_FOLDER')
    db_uri = current_app.config.get('SQLALCHEMY_DATABASE_URI')

    if not yes: # Only prompt if --yes is not provided
        if not click.confirm(click.style(_("WARNING: This will overwrite existing data. Are you sure you want to restore from %(path)s?") % {'path': backup_file_path}, fg='yellow'), abort=True):
            return # Should be redundant due to abort=True
    else:
        click.echo(click.style(_("Restore initiated with --yes flag, proceeding without interactive confirmation."), fg='magenta'))


    click.echo(_("Starting restore process from %(path)s...") % {'path': backup_file_path})

    with tempfile.TemporaryDirectory() as temp_dir:
        try:
            # Extract the main backup archive
            click.echo(_("Extracting backup archive..."))
            with tarfile.open(backup_file_path, "r:gz") as tar:
                # Get members to identify db dump and uploads archive
                members = tar.getmembers()
                db_dump_member = None
                uploads_archive_member = None

                for member in members:
                    if member.name.endswith('.sql') or member.name.endswith('.db'): # Crude check, might need refinement
                        db_dump_member = member
                    elif member.name == 'uploads.tar.gz' or (member.name.startswith('uploads') and member.name.endswith('.tar.gz')): # handles 'uploads/...' if base was 'uploads'
                        uploads_archive_member = member

                if not db_dump_member:
                    raise Exception(_("Database dump not found in the backup archive."))

                # Extract all to temp_dir for simplicity, then use paths
                tar.extractall(path=temp_dir)

                # Construct paths to extracted files
                # Need to handle if arcname in backup was just basename or included a path
                extracted_db_dump_path = None
                for root, dirs, files in os.walk(temp_dir):
                    if db_dump_member.name in files: # Simple name check
                         extracted_db_dump_path = os.path.join(root, db_dump_member.name)
                         break
                    # More robust: check against all extracted files if name isn't exact
                    for f_name in files:
                        if f_name == os.path.basename(db_dump_member.name): # Check basename if path was stripped/modified
                            extracted_db_dump_path = os.path.join(root, f_name)
                            break
                    if extracted_db_dump_path: break

                if not extracted_db_dump_path or not os.path.exists(extracted_db_dump_path):
                     raise Exception(_("Failed to locate extracted database dump: %(name)s") % {'name': db_dump_member.name})


                extracted_uploads_archive_path = None
                if uploads_archive_member:
                    for root, dirs, files in os.walk(temp_dir):
                        if uploads_archive_member.name in files:
                            extracted_uploads_archive_path = os.path.join(root, uploads_archive_member.name)
                            break
                        for f_name in files: # Check basename
                            if f_name == os.path.basename(uploads_archive_member.name):
                                extracted_uploads_archive_path = os.path.join(root, f_name)
                                break
                        if extracted_uploads_archive_path: break

                    if not extracted_uploads_archive_path or not os.path.exists(extracted_uploads_archive_path):
                        click.echo(click.style(_("Warning: Uploads archive %(name)s found in tar but not located after extraction. Skipping uploads restore.") % {'name': uploads_archive_member.name}, fg='yellow'))
                        extracted_uploads_archive_path = None


            click.echo(click.style(_("Backup archive extracted."), fg='green'))

            # Restore Database
            parsed_uri = urlparse(db_uri)
            db_type = parsed_uri.scheme
            click.echo(_("Restoring database (%(type)s)...") % {'type': db_type})

            if db_type.startswith('postgresql'):
                pg_user = parsed_uri.username
                pg_password = parsed_uri.password
                pg_host = parsed_uri.hostname
                pg_port = parsed_uri.port
                pg_dbname = parsed_uri.path.lstrip('/')

                # Drop existing tables - More complex for PostgreSQL, often done by dropping and recreating DB
                # or by using pg_restore with --clean option if the dump was made with -Fc (custom format).
                # For SQL dump, we might need to connect and drop tables manually or ensure dump has DROP commands.
                # A simpler approach for SQL dump is to ensure it has 'DROP TABLE IF EXISTS ...'
                # For now, assume the dump can be applied directly. `pg_dump` usually includes `DROP TABLE` statements.

                # `psql` command
                cmd = ['psql', '--dbname=' + db_uri, '-f', extracted_db_dump_path]

                env = os.environ.copy()
                if pg_password:
                    env['PGPASSWORD'] = pg_password

                click.echo(_("Attempting PostgreSQL restore using psql..."))
                # psql can be verbose, capture_output might be large.
                # Consider -q (quiet) or specific error checks.
                process = subprocess.run(cmd, env=env, capture_output=True, text=True)
                if process.returncode != 0:
                    click.echo(click.style(_("Error during psql restore: %(stderr)s\n%(stdout)s") % {'stderr': process.stderr, 'stdout': process.stdout}, fg='red'))
                    raise Exception("psql restore failed")
                click.echo(click.style(_("Database restored successfully."), fg='green'))

            elif db_type == 'sqlite':
                db_path = parsed_uri.path.lstrip('/')
                if not os.path.isabs(db_path):
                    db_path = os.path.join(current_app.instance_path, db_path)

                # Ensure directory for SQLite file exists
                db_dir = os.path.dirname(db_path)
                if not os.path.exists(db_dir):
                    os.makedirs(db_dir)

                import shutil
                shutil.copy2(extracted_db_dump_path, db_path) # extracted_db_dump_path is the .db file for sqlite
                click.echo(click.style(_("SQLite database restored: %(path)s") % {'path': db_path}, fg='green'))
            else:
                click.echo(click.style(_("Error: Unsupported database type for restore: %(type)s") % {'type': db_type}, fg='red'))
                return

            # Restore Uploads
            if extracted_uploads_archive_path and os.path.exists(extracted_uploads_archive_path):
                if upload_folder and os.path.exists(upload_folder):
                    click.echo(_("Removing existing uploads from %(path)s...") % {'path': upload_folder})
                    import shutil
                    # Be careful with shutil.rmtree, ensure upload_folder is what you expect
                    for item in os.listdir(upload_folder):
                        item_path = os.path.join(upload_folder, item)
                        if os.path.isdir(item_path):
                            shutil.rmtree(item_path)
                        else:
                            os.remove(item_path)
                elif upload_folder:
                    click.echo(_("Upload folder %(path)s does not exist, creating...") % {'path': upload_folder})
                    os.makedirs(upload_folder, exist_ok=True)

                if upload_folder:
                    click.echo(_("Extracting uploads to %(path)s...") % {'path': upload_folder})
                    with tarfile.open(extracted_uploads_archive_path, "r:gz") as tar:
                        # When archiving, we used arcname=os.path.basename(upload_folder).
                        # So, the archive contains a single directory named e.g., "uploads".
                        # We need to extract its contents into the target upload_folder.

                        # To avoid extracting the parent "uploads" dir itself into upload_folder,
                        # list members and adjust paths or extract member by member.
                        # Simpler: extract all to a temp sub-directory, then move contents.
                        temp_upload_extract_dir = os.path.join(temp_dir, "temp_uploads_extracted")
                        os.makedirs(temp_upload_extract_dir, exist_ok=True)
                        tar.extractall(path=temp_upload_extract_dir)

                        # The actual content is likely in a subdirectory within temp_upload_extract_dir
                        # (e.g., temp_upload_extract_dir/uploads/*)
                        extracted_content_source_dir = temp_upload_extract_dir
                        # Check if there's a single directory inside, which is common
                        extracted_items = os.listdir(temp_upload_extract_dir)
                        if len(extracted_items) == 1 and os.path.isdir(os.path.join(temp_upload_extract_dir, extracted_items[0])):
                            extracted_content_source_dir = os.path.join(temp_upload_extract_dir, extracted_items[0])

                        for item in os.listdir(extracted_content_source_dir):
                            s = os.path.join(extracted_content_source_dir, item)
                            d = os.path.join(upload_folder, item)
                            if os.path.isdir(s):
                                shutil.copytree(s, d, dirs_exist_ok=True)
                            else:
                                shutil.copy2(s, d)
                    click.echo(click.style(_("Uploads restored."), fg='green'))
            else:
                click.echo(_("No uploads archive found in backup or failed to locate. Skipping uploads restore."))

            click.echo(click.style(_("Restore completed successfully."), fg='green'))

        except Exception as e:
            click.echo(click.style(_("Restore failed: %(error)s") % {'error': str(e)}, fg='red'))
        finally:
            # temp_dir and its contents are automatically removed
            pass


def register_cli_commands(app):
    app.cli.add_command(create_admin_command)
    # The seed_message_templates_command is registered via pakmo.utils.seed_data.register_cli_commands

    app.cli.add_command(backup_restore_group) # Register the group
