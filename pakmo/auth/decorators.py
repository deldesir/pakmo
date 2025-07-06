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

        is_admin = False
        if hasattr(current_user, 'user_roles_association'): # Check if the relationship exists
            for user_role_assoc in current_user.user_roles_association:
                if user_role_assoc.role and (user_role_assoc.role.name == 'Admin' or user_role_assoc.role.name == 'SystemAdmin'):
                    is_admin = True
                    break

        if not is_admin:
            # flash(_('You do not have permission to access this page.'), 'danger')
            return redirect(url_for('main.forbidden')) # Redirect to a route that renders 403.html
        return f(*args, **kwargs)
    return decorated_function
