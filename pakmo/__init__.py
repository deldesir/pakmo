import os # For os.makedirs if used, and other path operations
from flask import Flask, request, session, g, current_app
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_login import LoginManager, current_user
from flask_babel import Babel
from flask_bootstrap import Bootstrap5
from config import config # Import the config dictionary
from .celery_app import celery, make_celery

db = SQLAlchemy()
migrate = Migrate()
login_manager = LoginManager()
babel = Babel()
bootstrap = Bootstrap5() # Initialize Bootstrap object
# 'celery' is now imported from .celery_app, no longer defined as None here

def get_locale():
    if hasattr(g, 'user') and g.user and hasattr(g.user, 'locale') and g.user.locale:
        return g.user.locale
    if 'locale' in session:
        return session['locale']
    # Ensure we pass a list of language codes to best_match from the LANGUAGES dict
    supported_langs = list(current_app.config.get('LANGUAGES', {'en': 'English'}).keys())
    return request.accept_languages.best_match(supported_langs)


def create_app(config_name='default'): # Parameter is now config_name string
    """
    Factory function to create and configure the Flask application.
    Uses a config_name to select configuration from config.py.
    """
    app = Flask(__name__, instance_relative_config=True) # Enable instance folder

    # Load configuration from the selected class in config.py
    selected_config_class = config.get(config_name)
    if selected_config_class is None:
        raise ValueError(f"Configuration '{config_name}' not found in config.py. Available: {list(config.keys())}")
    app.config.from_object(selected_config_class)

    # Ensure instance folder exists (Flask creates it on first access to app.instance_path if instance_relative_config=True)
    # Explicit creation can be done here if needed before any extension accesses it,
    # but selected_config_class.init_app(app) is a better place for such app-specific init.
    try:
        if not os.path.exists(app.instance_path):
            os.makedirs(app.instance_path)
    except OSError:
        pass # Folder already exists or other issue (e.g. permissions)

    # Call init_app from the config class if it exists
    if hasattr(selected_config_class, 'init_app'):
        selected_config_class.init_app(app)


    # Celery Configuration - can be set in config classes or use defaults
    # These setdefault calls ensure Celery config is present if not in the chosen Config object.
    # Use environment variables for sensitive info in production
    app.config.setdefault('CELERY_BROKER_URL', 'redis://localhost:6379/0')
    app.config.setdefault('CELERY_RESULT_BACKEND', 'redis://localhost:6379/0')

    # Initialize extensions after app is created
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    babel.init_app(app, locale_selector=get_locale) # Removed JIT_domain=False
    bootstrap.init_app(app) # Initialize Bootstrap with the app

    # Updated LANGUAGES to be a dictionary for display names, and ensure 'ht' is present.
    # The get_locale function will use the keys of this dictionary.
    app.config.setdefault('LANGUAGES', {
        'en': 'English',
        'fr': 'Français',
        'es': 'Español',
        'ht': 'Kreyòl Ayisyen'
    })
    app.config.setdefault('BABEL_DEFAULT_LOCALE', 'en')
    # 'translations' directory is inside the 'pakmo' package (app root)
    app.config.setdefault('BABEL_TRANSLATION_DIRECTORIES', 'translations')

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

    # Initialize Celery by configuring the imported instance
    make_celery(app) # This now configures the celery instance imported from .celery_app

    # Add any configurations, extensions, and blueprints here
    # For example:
    # app.register_blueprint(main_blueprint)

    # Register CLI commands
    from . import cli
    cli.register_cli_commands(app)

    return app
