from flask import render_template, redirect, url_for, flash, current_app
from flask_login import login_user
from werkzeug.security import generate_password_hash
from pakmo import db
from pakmo.setup import bp
from .forms import AdminSetupForm
from pakmo.models import User, Person, Role, UserRole, Permission, RolePermission # Added Permission, RolePermission
from pakmo.utils.app_status import is_initial_admin_setup_complete, mark_initial_admin_setup_complete
from flask_babel import _ # For flashing messages

# System Admin Role configuration
SYSTEM_ADMIN_ROLE_NAME = "SystemAdmin"
SYSTEM_ADMIN_ROLE_DESCRIPTION = "System Administrator with full permissions."
# Permissions to grant to SystemAdmin role
SYSTEM_ADMIN_PERMISSIONS = [
    {'name': 'system:admin', 'desc': 'Overall system administration capabilities.'},
    {'name': 'user:manage', 'desc': 'Manage users (create, edit, delete).'},
    {'name': 'role:manage', 'desc': 'Manage roles and permissions.'},
    {'name': 'course:manage', 'desc': 'Manage courses, subjects, academic periods, etc.'},
    {'name': 'settings:manage', 'desc': 'Manage site-wide settings.'},
    # Add other critical permissions as needed
]


def ensure_system_admin_role_and_permissions():
    """
    Ensures the SystemAdmin role and its core permissions exist.
    Returns the SystemAdmin role object.
    This function expects to be called within an active DB session context.
    It adds objects to the session but does not commit them itself, allowing
    the caller to manage the transaction.
    """
    # Ensure permissions exist
    perm_objects = []
    for perm_data in SYSTEM_ADMIN_PERMISSIONS:
        perm = db.session.query(Permission).filter_by(name=perm_data['name']).first()
        if not perm:
            perm = Permission(name=perm_data['name'], description=perm_data['desc'])
            db.session.add(perm)
        perm_objects.append(perm)

    # It's important to flush here if new permissions were added AND their IDs are needed
    # for RolePermission creation immediately, AND the role itself might be new.
    # If RolePermission uses the objects directly, SQLAlchemy might handle relationships.
    # For safety, flushing can ensure IDs are available if objects are new.
    db.session.flush()


    # Ensure SystemAdmin role exists
    admin_role = db.session.query(Role).filter_by(name=SYSTEM_ADMIN_ROLE_NAME, school_id=None).first()
    if not admin_role:
        admin_role = Role(name=SYSTEM_ADMIN_ROLE_NAME, description=SYSTEM_ADMIN_ROLE_DESCRIPTION, school_id=None)
        db.session.add(admin_role)
        db.session.flush() # Ensure role has ID for RolePermission if it's new

    # Assign permissions to SystemAdmin role
    if admin_role and admin_role.id: # Ensure role is valid and has an ID
        for perm_obj in perm_objects:
            if perm_obj and perm_obj.id: # Ensure permission object is valid and has an ID
                existing_rp = db.session.query(RolePermission).filter_by(role_id=admin_role.id, permission_id=perm_obj.id).first()
                if not existing_rp:
                    rp = RolePermission(role_id=admin_role.id, permission_id=perm_obj.id)
                    db.session.add(rp)
            else:
                # Log or raise an error if a permission object is invalid
                current_app.logger.warning(f"Invalid permission object encountered during SystemAdmin role setup: {perm_obj}")
    elif not admin_role : # if admin_role is None or has no ID after creation attempt
        current_app.logger.error("SystemAdmin role object is invalid or has no ID after creation attempt.")
        # This state indicates a problem, potentially raise an exception or return None to signal failure
        return None

    return admin_role


@bp.route('/create_admin', methods=['GET', 'POST'])
def create_admin():
    if is_initial_admin_setup_complete():
        flash(_('Initial setup has already been completed.'), 'info')
        return redirect(url_for('main.index'))

    form = AdminSetupForm()
    if form.validate_on_submit():
        try:
            # Ensure SystemAdmin Role and its permissions exist
            # This function adds to session but doesn't commit.
            admin_role = ensure_system_admin_role_and_permissions()

            if not admin_role or not admin_role.id:
                flash(_('Critical error: Could not create or find SystemAdmin role. Please check logs.'), 'danger')
                current_app.logger.error("Admin setup failed: SystemAdmin role ID not available or role object is None after ensure_system_admin_role_and_permissions.")
                # No rollback needed here yet as ensure_system_admin_role_and_permissions only adds to session
                return render_template('setup/create_admin.html', title=_('Initial Admin Setup'), form=form)

            # Create Person
            # Consider adding first_name and last_name to the AdminSetupForm for more complete Person details
            new_person = Person(
                first_name=form.username.data.strip(), # Using username as first_name for simplicity
                last_name="Administrator",    # Default last_name
                email=form.email.data.strip().lower()
            )
            db.session.add(new_person)
            db.session.flush()  # To get new_person.id

            # Create User
            hashed_password = generate_password_hash(form.password.data)
            new_user_account = User(
                username=form.username.data.strip(),
                password_hash=hashed_password,
                person_id=new_person.id,
                is_active_user=1 # Ensure the admin user is active by default
            )
            db.session.add(new_user_account)
            db.session.flush() # To get new_user_account.id

            # Assign SystemAdmin role to the new user
            user_role_assignment = UserRole(user_id=new_user_account.id, role_id=admin_role.id)
            db.session.add(user_role_assignment)

            # Commit all DB changes: Role, Permissions, RolePermissions, Person, User, UserRole
            db.session.commit()

            # Mark setup as complete (this also commits to DB)
            # It's important this is done AFTER the main transaction commits successfully.
            # If mark_initial_admin_setup_complete were to fail after the main commit,
            # the admin would be created but setup might not be marked complete.
            # For robustness, this could be part of the same transaction, or have its own error handling.
            # Given its simplicity, separate commit is acceptable for now.
            mark_initial_admin_setup_complete()

            # Log in the newly created admin user
            login_user(new_user_account, remember=True) # Optionally remember the user

            flash(_('Admin account created successfully. You are now logged in.'), 'success')
            return redirect(url_for('main.index'))

        except Exception as e:
            db.session.rollback() # Rollback the main transaction
            flash(_('An error occurred during setup: %(error)s. Please try again or check server logs.', error=str(e)), 'danger')
            current_app.logger.error(f"Admin setup failed: {e}", exc_info=True)

    return render_template('setup/create_admin.html', title=_('Initial Admin Setup'), form=form)
