from flask import Flask, request, session, g, current_app, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_login import LoginManager, current_user
from flask_babel import Babel
from flask_bootstrap import Bootstrap5 # Import Bootstrap
from flask_wtf.csrf import CSRFProtect # Import CSRFProtect
from config import Config
# Removed Celery imports: from .celery_app import celery, make_celery

db = SQLAlchemy()
migrate = Migrate()
login_manager = LoginManager()
babel = Babel()
bootstrap = Bootstrap5() # Initialize Bootstrap object
csrf = CSRFProtect() # Create CSRFProtect instance

def get_locale():
    # If testing, force 'en' to ensure predictable test outcomes
    if hasattr(current_app, 'testing') and current_app.testing:
        return 'en'

    # Check if we are in a request context
    if request:
        # Determine preferred locale if request context is active
        preferred_locale = None
        # Use g.user if available (set in before_request)
        if hasattr(g, 'user') and g.user and hasattr(g.user, 'locale') and g.user.locale:
            preferred_locale = g.user.locale
        elif 'locale' in session:
            preferred_locale = session['locale']

        if preferred_locale == 'ht': # User's preference is 'ht'
            return 'fr_CA'  # Map 'ht' to 'fr_CA' for Babel (workaround)
        if preferred_locale:
            return preferred_locale

        # If no specific locale set by user/session, try matching accepted languages
        supported_langs = list(current_app.config.get('LANGUAGES', {'en': 'English'}).keys())
        matched_locale = request.accept_languages.best_match(supported_langs)

        if matched_locale == 'ht': # Browser preference is 'ht'
            return 'fr_CA'  # Also map 'ht' from browser preferences to 'fr_CA'

        return matched_locale
    else:
        # Outside of a request context (e.g., CLI), use the default locale.
        # Or, you could try to get it from an environment variable if needed for CLI.
        return current_app.config.get('BABEL_DEFAULT_LOCALE', 'en')


def create_app(config_class=Config):
    """
    Factory function to create and configure the Flask application.
    """
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Removed Celery Configuration
    # app.config.setdefault('CELERY_BROKER_URL', 'redis://localhost:6379/0')
    # app.config.setdefault('CELERY_RESULT_BACKEND', 'redis://localhost:6379/0')

    # Initialize extensions after app is created
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'

    # Custom unauthorized handler for API requests
    from .api.errors import json_error_response # Ensure this import is available
    @login_manager.unauthorized_handler
    def unauthorized():
        # Check if the request endpoint is part of the API blueprint or path starts with /api/
        if request.blueprint == 'api_v1' or (request.endpoint and request.endpoint.startswith('api_v1.')) or request.path.startswith('/api/'):
            return json_error_response(401, "Authentication is required to access this resource.", error_type="Unauthorized")
        # For non-API requests, redirect to login page as default
        return redirect(url_for('auth.login', next=request.path))

    babel.init_app(app, locale_selector=get_locale) # Removed JIT_domain=False
    bootstrap.init_app(app) # Initialize Bootstrap with the app
    csrf.init_app(app) # Initialize CSRFProtect with the app

    # BABEL_DEFAULT_LOCALE, LANGUAGES, and BABEL_TRANSLATION_DIRECTORIES are now set in config.py
    # Ensure they are loaded correctly from there by app.config.from_object(config_class)
    # No need for setdefault here for those specific keys if they are in Config class.

    from . import models
    from .auth import bp as auth_bp
    app.register_blueprint(auth_bp, url_prefix='/auth')

    from .main import bp as main_bp
    app.register_blueprint(main_bp)

    from .admin import bp as admin_bp
    app.register_blueprint(admin_bp, url_prefix='/admin')

    from .api import api_bp as api_v1_blueprint # Import the API blueprint
    app.register_blueprint(api_v1_blueprint, url_prefix='/api/v1') # Register it

    from .api.reports_routes import reports_bp as api_reports_blueprint # Import Reports API blueprint
    app.register_blueprint(api_reports_blueprint, url_prefix='/api/v1/reports') # Register it

    from .dashboard import dashboard_bp as main_dashboard_blueprint # Import Dashboard blueprint
    app.register_blueprint(main_dashboard_blueprint, url_prefix='/dashboard') # Register it

    from .setup import bp as setup_bp # Import Setup blueprint
    app.register_blueprint(setup_bp) # Register it (url_prefix is in blueprint definition)

    from sqlalchemy import inspect # Import inspect
    from pakmo.utils.app_status import is_initial_admin_setup_complete

    @app.before_request
    def check_initial_setup():
        # Check if initial setup is complete.
        # We need to allow access to the setup blueprint itself and static files.
        # Also, API requests probably shouldn't be redirected to HTML setup page.
        # And auth routes like login/logout should also be accessible.

        # Skip check if running CLI commands or if DB is not initialized (e.g. during migrations)
        # This check might be too simplistic for all CLI scenarios but covers flask shell / flask run.
        if request.blueprint == 'cli' or not inspect(db.engine).has_table('site_setting'):
             # A more robust check for "is database ready?" might be needed
             # For now, checking for 'site_setting' table existence implies migrations have run at least partially.
             # If 'site_setting' doesn't exist, is_initial_admin_setup_complete() would likely fail.
            return

        # Check if setup is complete
        # This needs to be callable even if the database is not fully populated,
        # so is_initial_admin_setup_complete() must handle cases where SiteSetting table might be empty.
        try:
            setup_done = is_initial_admin_setup_complete()
        except Exception as e:
            # This might happen if the database isn't fully initialized yet (e.g., during first migration)
            # We should probably let the request proceed or log an error.
            # For safety, if we can't determine setup status, let's assume it's not done but avoid redirect loops.
            current_app.logger.warning(f"Could not determine initial setup status: {e}. Allowing request to proceed to avoid loops during initial migration/setup phases.")
            return


        if not setup_done:
            # Allow access to the setup blueprint, static files, and auth blueprint
            if request.blueprint == 'setup' or \
               request.endpoint == 'static' or \
               request.blueprint == 'auth' or \
               (request.blueprint == 'api_v1' and request.endpoint == 'api_v1.status_check'): # Allow API status check
                return

            # For all other endpoints, redirect to the setup page.
            # This ensures that users are forced to complete setup first.
            current_app.logger.info(f"Initial setup not complete. Redirecting to setup page from {request.endpoint}")
            return redirect(url_for('setup.create_admin'))

    @app.before_request
    def before_request_handler():
        g.user = current_user
        # If user is authenticated and has a locale preference, use it
        if current_user.is_authenticated and hasattr(current_user, 'locale') and current_user.locale:
            session['locale'] = current_user.locale
            g.locale = current_user.locale # Set for current request
        # Else if locale is stored in session (e.g. from a language selector form)
        elif 'locale' in session:
            g.locale = session['locale']
        # Else, fall back to browser preference or default
        else:
            # get_locale() will determine the best match based on Accept-Languages
            # or the default if no match. We don't need to explicitly set g.locale here
            # as Babel will use the result of get_locale().
            # However, if you need g.locale for other purposes in the request, set it:
            g.locale = get_locale()

    # Removed Celery initialization: make_celery(app)

    # Add any configurations, extensions, and blueprints here
    # For example:
    # app.register_blueprint(main_blueprint)

    # Initialize APScheduler
    import os # For WERKZEUG_RUN_MAIN check
    from apscheduler.schedulers.background import BackgroundScheduler
    from apscheduler.jobstores.memory import MemoryJobStore
    from apscheduler.executors.pool import ThreadPoolExecutor

    jobstores = {
        'default': MemoryJobStore()
    }
    executors = {
        'default': ThreadPoolExecutor(10) # Max 10 concurrent threads for jobs
    }
    job_defaults = {
        'coalesce': False,
        'max_instances': 3 # Max 3 instances of the same job running concurrently
    }
    scheduler = BackgroundScheduler(jobstores=jobstores, executors=executors, job_defaults=job_defaults, timezone='UTC')

    # It's important to start the scheduler only if the app is the main process
    # and not a sub-process created by Flask's reloader in development.
    # However, for simplicity in many setups, starting it directly is common.
    # If issues with duplicate jobs arise in dev, more sophisticated checks are needed.
    if not app.debug or os.environ.get('WERKZEUG_RUN_MAIN') == 'true':
        if not scheduler.running:
             scheduler.start()
             app.logger.info("APScheduler started.")
        else:
            app.logger.info("APScheduler already running.")

        # Schedule the backup cleanup job if enabled in config
        if app.config.get('BACKUP_RETENTION_POLICY_ENABLED'):
            scheduler.add_job(
                func='pakmo.tasks_apscheduler:cleanup_old_backups_task',
                trigger='cron',  # Example: run daily at 2 AM
                hour=2,
                minute=0,
                id='cleanup_old_backups_job',
                replace_existing=True,
                misfire_grace_time=3600 # Allow to run up to 1 hour late if scheduler was down
            )
            app.logger.info("Scheduled job 'cleanup_old_backups_job' for daily execution.")
        else:
            app.logger.info("Backup retention policy is disabled. Cleanup job not scheduled.")


    # Make scheduler available in app context if needed, or just import it where used.
    app.scheduler = scheduler


    # Register CLI commands
    from . import cli as main_cli # Alias to avoid potential naming conflicts
    main_cli.register_cli_commands(app) # Registers commands from cli.py (like create-admin, backup-restore)

    from .utils import seed_data as seed_data_utils # Import the seed_data module
    seed_data_utils.register_cli_commands(app) # Register commands from seed_data.py (seed-all, seed-templates, etc.)

    # Register context processors
    from .context_processors import utility_processor # Changed import
    app.context_processor(utility_processor) # Changed registration

    return app
