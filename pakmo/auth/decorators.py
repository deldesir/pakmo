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
        if getattr(current_user, 'role', None) != 'Admin':
            # flash(_('You do not have permission to access this page.'), 'danger') # Flashing can be done by the error handler
            return redirect(url_for('main.forbidden')) # Redirect to a route that renders 403.html
        return f(*args, **kwargs)
    return decorated_function
