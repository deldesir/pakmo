from flask import render_template
from flask_login import login_required
from . import bp

from flask_babel import _

@bp.route('/')
@bp.route('/index')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard.index'))

    # The session-based redirect for language is removed.
    # BABEL_DEFAULT_LOCALE in config.py now handles the default language.
    return render_template('index.html', title=_('Welcome'), current_app=current_app)

@bp.route('/forbidden')
@login_required # User should be logged in to know they are forbidden vs just needing login
def forbidden():
    # This route can be used to explicitly show the 403 page
    # Or we can rely on the error handler below.
    # For now, let's make it render the template directly.
    flash(_('You do not have permission to access the requested page.'), 'danger')
    return render_template('errors/403.html', current_app=current_app), 403

@bp.app_errorhandler(403) # Registering with app_errorhandler makes it global
def forbidden_error(error):
    # Log the error if needed
    # from flask import current_app
    # current_app.logger.warning(f"Forbidden access attempt: {error}")
    # The flash message is now in the main.forbidden route or handled by the decorator's redirect.
    # For a generic 403 handler, it might be better not to flash, or flash a very generic message,
    # as this handler can be triggered by various events.
    return render_template('errors/403.html', current_app=current_app), 403

# Import admin_required decorator
from ..auth.decorators import admin_required
from flask import redirect, url_for, session, current_app, request, flash
from flask_login import current_user
from .. import db # For database operations
from ..utils.redirects import local_redirect_target

@bp.route('/set_language/<language_code>')
def set_language(language_code):
    # Validate the language code
    if language_code not in current_app.config['LANGUAGES']:
        flash(_('Invalid language selected.'), 'danger')
        return redirect(local_redirect_target(request.referrer) or url_for('main.index'))

    session['locale'] = language_code
    if current_user.is_authenticated:
        current_user.locale = language_code
        db.session.commit()
        flash(_('Language updated to %(language)s.', language=current_app.config['LANGUAGES'][language_code]), 'success')
    else:
        flash(_('Language set to %(language)s for this session.', language=current_app.config['LANGUAGES'][language_code]), 'info')

    return redirect(local_redirect_target(request.referrer) or url_for('main.index'))


@bp.route('/admin_only')
@login_required
@admin_required
def admin_only():
    return "Welcome, Admin!" # Simple response for testing
