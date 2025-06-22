from flask import render_template
from flask_login import login_required
from . import bp

from flask_babel import _

@bp.route('/')
@bp.route('/index')
@login_required
def index():
    return render_template('index.html', title=_('Home'))

@bp.route('/forbidden')
@login_required # User should be logged in to know they are forbidden vs just needing login
def forbidden():
    # This route can be used to explicitly show the 403 page
    # Or we can rely on the error handler below.
    # For now, let's make it render the template directly.
    flash(_('You do not have permission to access the requested page.'), 'danger')
    return render_template('errors/403.html'), 403

@bp.app_errorhandler(403) # Registering with app_errorhandler makes it global
def forbidden_error(error):
    # Log the error if needed
    # from flask import current_app
    # current_app.logger.warning(f"Forbidden access attempt: {error}")
    # The flash message is now in the main.forbidden route or handled by the decorator's redirect.
    # For a generic 403 handler, it might be better not to flash, or flash a very generic message,
    # as this handler can be triggered by various events.
    return render_template('errors/403.html'), 403

# Import admin_required decorator
from ..auth.decorators import admin_required

@bp.route('/admin_only')
@login_required
@admin_required
def admin_only():
    return "Welcome, Admin!" # Simple response for testing
