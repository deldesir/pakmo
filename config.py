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
INSTANCE_FOLDER_PATH = os.path.join(basedir, 'instance')
if not os.path.exists(INSTANCE_FOLDER_PATH):
    try:
        os.makedirs(INSTANCE_FOLDER_PATH)
        print(f"INFO: Instance folder created at {INSTANCE_FOLDER_PATH}") # For logging/verification
    except OSError as e:
        # Handle potential race condition if another process creates it
        if not os.path.isdir(INSTANCE_FOLDER_PATH):
            raise # Raise error if it's not a directory after attempting to create


class Config:
    """
    Configuration class for the Flask application.
    """
    SECRET_KEY = os.environ.get('SECRET_KEY') or secrets.token_hex(16)

    # Database Configuration
    # Use DATABASE_URL from environment if available (e.g., for PostgreSQL in Docker/production)
    # Otherwise, default to a SQLite database in the 'instance' folder.
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or \
        'sqlite:///' + os.path.join(INSTANCE_FOLDER_PATH, 'pakmo_app.db')

    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # File Upload Configuration
    # UPLOAD_FOLDER is defined relative to this config file's location (project root)
    # and then into the instance folder.
    UPLOAD_FOLDER = os.path.join(INSTANCE_FOLDER_PATH, 'uploads')
    # Ensure UPLOAD_FOLDER also exists (can be done at app init or here)
    # For now, assuming app or first upload will create it if needed, or add:
    # if not os.path.exists(UPLOAD_FOLDER):
    #     try:
    #         os.makedirs(UPLOAD_FOLDER)
    #     except OSError: pass # handle error

    # Reporting Configuration
    APP_LOGO_PATH_FOR_REPORTS = os.environ.get('APP_LOGO_PATH_FOR_REPORTS') or None # e.g., "instance/report_logo.png" (relative to instance_path) or "static/images/logo.png" (relative to static folder)
    # If using relative path like "instance/report_logo.png", the report generators would need to prepend app.instance_path.
    # If "static/images/logo.png", then app.static_folder.
    # For simplicity, an absolute path or a path resolvable from where reports are generated is best.
    # Setting to None if not provided in ENV. Report generators should handle None.

    # Internationalization
    BABEL_DEFAULT_LOCALE = 'fr_CA'  # Default language (Haitian Creole mapped to fr_CA)
    LANGUAGES = {
        'en': 'English',
        'fr': 'Français',
        'es': 'Español',
        'ht': 'Kreyòl Ayisyen'  # 'ht' is the code used in URLs, maps to 'fr_CA' in get_locale
    }
    BABEL_TRANSLATION_DIRECTORIES = 'translations' # Relative to application root (pakmo folder)

    # UI Configuration
    # Controls whether the brand name (e.g., "Pakmo") is shown in the navbar.
    # Set to 'False' for a white-label experience.
    # Can be overridden by environment variable: PAKMO_SHOW_NAVBAR_BRAND
    SHOW_NAVBAR_BRAND = os.environ.get('PAKMO_SHOW_NAVBAR_BRAND', 'False').lower() in ('true', '1', 't')


    # Backup Configuration
    BACKUP_FOLDER = os.path.join(INSTANCE_FOLDER_PATH, 'backups')
    # Ensure BACKUP_FOLDER exists
    if not os.path.exists(BACKUP_FOLDER):
        try:
            os.makedirs(BACKUP_FOLDER)
            # print(f"INFO: Backup folder created at {BACKUP_FOLDER}") # For logging/verification - can be noisy
        except OSError as e:
            # Handle potential race condition if another process creates it
            if not os.path.isdir(BACKUP_FOLDER):
                raise # Raise error if it's not a directory after attempting to create

    # Backup Retention Policy Configuration
    # These can be overridden by environment variables for more flexibility.
    # Example: os.environ.get('BACKUP_RETENTION_POLICY_ENABLED', 'False').lower() in ('true', '1', 't')
    BACKUP_RETENTION_POLICY_ENABLED = os.environ.get('BACKUP_RETENTION_POLICY_ENABLED', 'False').lower() in ('true', '1', 't')
    BACKUP_RETENTION_MAX_COUNT = int(os.environ.get('BACKUP_RETENTION_MAX_COUNT', 0)) # 0 means no limit by count
    BACKUP_RETENTION_MAX_AGE_DAYS = int(os.environ.get('BACKUP_RETENTION_MAX_AGE_DAYS', 0)) # 0 means no limit by age

    # Add other configurations as needed, e.g., for mail


class TestingConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'  # Use in-memory SQLite for tests
    WTF_CSRF_ENABLED = False  # Disable CSRF forms protection in testing
    # Add any other test-specific configurations
    # Removed Celery test configurations:
    # CELERY_TASK_ALWAYS_EAGER = True
    # CELERY_TASK_EAGER_PROPAGATES = True
    DEBUG = True # Often useful for tests too
    BOOTSTRAP_SERVE_LOCAL = True # Ensure local bootstrap files are used for tests
    # MAIL_SERVER = os.environ.get('MAIL_SERVER')
    # MAIL_PORT = int(os.environ.get('MAIL_PORT') or 587)
    # MAIL_USE_TLS = os.environ.get('MAIL_USE_TLS', 'true').lower() in ['true', 'on', '1']
    # MAIL_USERNAME = os.environ.get('MAIL_USERNAME')
    # MAIL_PASSWORD = os.environ.get('MAIL_PASSWORD')
    # ADMIN_EMAIL = os.environ.get('ADMIN_EMAIL')
