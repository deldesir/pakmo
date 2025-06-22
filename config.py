import os
import secrets

# Define basedir for constructing paths
basedir = os.path.abspath(os.path.dirname(__file__))

# Define and ensure instance folder exists
# Flask automatically creates app.instance_path if it doesn't exist when app.instance_path is accessed,
# but explicitly creating it here can be done for clarity or if paths are needed before app init.
# However, for SQLite URI, it's often better to rely on Flask's instance_path creation.
# Let's use a path that Flask will also recognize as its instance path.
# If the app is created with instance_relative_config=True, Flask sets app.instance_path.
# For SQLite, Flask typically expects the db in app.instance_path.
# Ensure instance folder exists (Flask creates it if `instance_relative_config=True` and path is accessed)
INSTANCE_FOLDER_PATH = os.path.join(basedir, 'instance')
# No need to manually create INSTANCE_FOLDER_PATH here if Flask's instance_relative_config=True is used.
# Flask will create it when app.instance_path is first accessed if it doesn't exist.

class Config:
    """Base configuration class."""
    SECRET_KEY = os.environ.get('SECRET_KEY') or secrets.token_hex(16)
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    UPLOAD_FOLDER = os.path.join(INSTANCE_FOLDER_PATH, 'uploads') # Will resolve correctly if app.instance_path is used
    APP_LOGO_PATH_FOR_REPORTS = os.environ.get('APP_LOGO_PATH_FOR_REPORTS') or None

    # Celery default config (can be overridden by ENV or specific app config)
    CELERY_BROKER_URL = os.environ.get('CELERY_BROKER_URL') or 'redis://localhost:6379/0'
    CELERY_RESULT_BACKEND = os.environ.get('CELERY_RESULT_BACKEND') or 'redis://localhost:6379/0'

    # Default values for other common settings
    DEBUG = False
    TESTING = False

    @staticmethod
    def init_app(app):
        # This method can be used to perform further app-specific configurations
        # not easily set by from_object, or to initialize extensions if not done in factory.
        # For example, ensuring UPLOAD_FOLDER exists:
        if not os.path.exists(app.config.get('UPLOAD_FOLDER', os.path.join(app.instance_path, 'uploads'))):
            try:
                os.makedirs(app.config.get('UPLOAD_FOLDER', os.path.join(app.instance_path, 'uploads')))
            except OSError as e:
                if not os.path.isdir(app.config.get('UPLOAD_FOLDER')):
                    raise # Re-raise if it's not a directory after attempting to create
        pass

class DevelopmentConfig(Config):
    DEBUG = True
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or \
        'sqlite:///' + os.path.join(INSTANCE_FOLDER_PATH, 'pakmo_dev.db') # Specific dev DB

class TestingConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = os.environ.get('TEST_DATABASE_URL') or \
        'sqlite:///:memory:' # In-memory SQLite for tests
    WTF_CSRF_ENABLED = False # Often disabled for tests

class ProductionConfig(Config):
    # Production specific settings
    # DATABASE_URL should be set in environment for production (e.g. PostgreSQL)
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL')
    # Ensure SECRET_KEY is definitely set from environment in production
    if not Config.SECRET_KEY and 'your_very_secret_flask_key_here' in Config.SECRET_KEY: # Check against default placeholder
        raise ValueError("SECRET_KEY must be set in environment for production.")
    if not SQLALCHEMY_DATABASE_URI:
        raise ValueError("DATABASE_URL must be set in environment for production.")

config = {
    'development': DevelopmentConfig,
    'testing': TestingConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig # Default to development if FLASK_CONFIG not set
}
