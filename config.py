import os
import secrets

class Config:
    """
    Configuration class for the Flask application.
    """
    SECRET_KEY = os.environ.get('SECRET_KEY') or secrets.token_hex(16)
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or \
        'sqlite:///pakmo.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    UPLOAD_FOLDER = os.path.join(os.path.abspath(os.path.dirname(__file__)), 'instance', 'uploads')
    APP_LOGO_PATH_FOR_REPORTS = None # Or e.g., "instance/report_logo.png" or "static/images/logo.png"
