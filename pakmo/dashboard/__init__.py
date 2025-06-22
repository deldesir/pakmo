from flask import Blueprint

dashboard_bp = Blueprint(
    'dashboard',
    __name__,
    template_folder='../templates/dashboard',  # Points to pakmo/templates/dashboard
    static_folder='../static/dashboard',    # Optional: if dashboard-specific static files needed
    static_url_path='/dashboard/static'     # Optional: URL for these specific static files
)

from . import routes  # Import routes at the end
