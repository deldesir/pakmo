from flask import Blueprint

api_bp = Blueprint('api_v1', __name__)

# Import routes and error handlers to register them with the blueprint
# These imports should generally be at the end to avoid circular dependencies
# if routes or errors import api_bp from here.
from . import routes # Keep errors import separate or ensure it doesn't cause issues
from .errors import json_error_response # Import the helper

@api_bp.errorhandler(400)
def bad_request_error(err):
    # Werkzeug HTTPExceptions (like abort(400)) have a .description attribute
    message = getattr(err, 'description', "Bad Request")
    return json_error_response(400, message, error_type="Bad Request")

@api_bp.errorhandler(401)
def unauthorized_error(err):
    message = getattr(err, 'description', "Unauthorized")
    return json_error_response(401, message, error_type="Unauthorized")

@api_bp.errorhandler(403)
def forbidden_error(err):
    message = getattr(err, 'description', "Forbidden")
    return json_error_response(403, message, error_type="Forbidden")

@api_bp.errorhandler(404)
def not_found_error(err):
    message = getattr(err, 'description', "Not Found")
    return json_error_response(404, message, error_type="Not Found")

@api_bp.errorhandler(500)
def internal_server_error(err):
    # For 500 errors, we might not want to pass err.description directly to client
    # depending on sensitivity of information.
    # from flask import current_app
    # current_app.logger.error(f"API Internal Server Error: {err}", exc_info=err)
    return json_error_response(500, "An internal server error occurred.", error_type="Internal Server Error")

# Ensure routes are imported after blueprint and error handlers are set up
# if routes themselves might raise errors that these handlers should catch during setup.
# However, typical Flask practice is to import routes at the end of __init__.py for the blueprint.
# The initial import of 'routes' and 'errors' should be fine.
# If errors.py itself tried to import api_bp, that would be the circular issue.
