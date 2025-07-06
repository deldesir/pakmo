from functools import wraps
from flask import flash, redirect, url_for, request
from flask_login import current_user
from flask_babel import _

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            flash(_('Please log in to access this page.'), 'warning')
            return redirect(url_for('auth.login', next=request.path))

        # New logic: Check roles via UserRole relationship
        # This requires User model to have a relationship like 'roles' or 'user_roles_association'
        # that links to Role model through UserRole.
        # Assuming `current_user.user_roles_association` gives UserRole objects,
        # and `user_role.role` gives the Role object.

        # Check if the user has the 'SystemAdmin' role (system-wide)
        # The has_role method was added to the User model.
        # school_id="__SYSTEM__" is a convention we defined for checking roles where role.school_id IS NULL.
        if not current_user.has_role("SystemAdmin", school_id="__SYSTEM__"):
            # Optionally, you could also check for a general 'Admin' role if your app uses it:
            # if not (current_user.has_role("SystemAdmin", school_id="__SYSTEM__") or \
            #         current_user.has_role("Admin")): # This checks for "Admin" role at any school or system level

            # flash(_('You do not have permission to access this page. System Administrator role required.'), 'danger')
            # Assuming 'main.forbidden' is a route that renders a 403 error page.
            # If not, flask.abort(403) can be used directly, which would require importing abort.
            return redirect(url_for('main.forbidden'))
        return f(*args, **kwargs)
    return decorated_function
