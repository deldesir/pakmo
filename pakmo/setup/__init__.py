from flask import Blueprint

bp = Blueprint('setup', __name__, template_folder='templates', url_prefix='/setup')

# Import routes after blueprint creation to avoid circular imports
from . import routes
