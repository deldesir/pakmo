# pakmo/cli.py
import click
from flask.cli import with_appcontext
from werkzeug.security import generate_password_hash

# Direct imports, assuming cli.py is part of the 'pakmo' package
# and db, User, Department are available in pakmo/__init__.py or pakmo/models.py
from . import db
from .models import User, Department, MessageTemplate # Added MessageTemplate

@click.command('create-admin')
@click.argument('email')
@click.argument('first_name')
@click.argument('last_name')
@click.argument('password')
@click.option('--department_name', default='Administration', show_default=True, help='Name of the department for the admin. It will be created if it doesn''t exist.')
@with_appcontext # Ensures app context is active, so db operations work
def create_admin_command(email, first_name, last_name, password, department_name):
    """Creates a new admin user and their department if it doesn't exist."""

    normalized_email = email.lower().strip()
    if User.query.filter_by(email=normalized_email).first():
        click.echo(click.style(f"Error: User with email {normalized_email} already exists.", fg='red'))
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
        click.echo(click.style(f"Department '{department_name}' will be created.", fg='yellow'))

    hashed_password = generate_password_hash(password, method='pbkdf2:sha256')

    # Normalize names
    normalized_first_name = first_name.strip()
    normalized_last_name = last_name.strip() if last_name else None

    if not normalized_first_name:
        click.echo(click.style(f"Error: First name cannot be empty.", fg='red'))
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
        click.echo(click.style(f"Admin user {admin_user.first_name} {admin_user.last_name or ''} ({admin_user.email}) created successfully in department '{department.name}'.", fg='green'))
    except Exception as e:
        db.session.rollback()
        click.echo(click.style(f"Error creating admin user: {e}", fg='red'))
        # If the error was due to department creation (e.g. unique constraint if fetched then created by race condition)
        # this rollback handles it.

# Function to register this command with the Flask app
def register_cli_commands(app):
    app.cli.add_command(create_admin_command)
    app.cli.add_command(seed_message_templates_command)
    # Add other commands here if any
    # Example: app.cli.add_command(another_command)

@click.command('seed-message-templates')
@with_appcontext
def seed_message_templates_command():
    """Seeds the database with default message templates if they don't exist."""

    default_templates = [
        {
            "name": "action_needed_whatsapp",
            "description": "Default WhatsApp message for students on the 'Action Needed' dashboard.",
            "template_text": "Hi {{student_name}}, we noticed you might need some assistance with '{{course_name}}'. Please let us know if we can help!"
        },
        {
            "name": "student_dashboard_whatsapp",
            "description": "Default WhatsApp message from the student's own dashboard.",
            "template_text": "Hi {{student_name}}, this is a message regarding your courses. How can we assist you today?"
        }
    ]

    templates_created_count = 0
    templates_skipped_count = 0

    for tpl_data in default_templates:
        existing_template = MessageTemplate.query.filter_by(name=tpl_data["name"]).first()
        if not existing_template:
            try:
                new_template = MessageTemplate(
                    name=tpl_data["name"],
                    template_text=tpl_data["template_text"],
                    description=tpl_data["description"]
                )
                db.session.add(new_template)
                db.session.commit()
                click.echo(click.style(f"Created message template: {tpl_data['name']}", fg='green'))
                templates_created_count += 1
            except Exception as e:
                db.session.rollback()
                click.echo(click.style(f"Error creating template {tpl_data['name']}: {e}", fg='red'))
        else:
            click.echo(click.style(f"Message template '{tpl_data['name']}' already exists. Skipped.", fg='yellow'))
            templates_skipped_count += 1

    if templates_created_count > 0:
        click.echo(click.style(f"Successfully created {templates_created_count} new message template(s).", fg='green'))
    if templates_skipped_count > 0:
        click.echo(click.style(f"Skipped {templates_skipped_count} existing message template(s).", fg='yellow'))
    if templates_created_count == 0 and templates_skipped_count == 0 :
         click.echo(click.style("No default templates were defined or needed to be processed.", fg='blue'))
    elif templates_created_count == 0 and templates_skipped_count > 0:
         click.echo(click.style("All default message templates already exist.", fg='blue'))
