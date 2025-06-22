from flask import jsonify

def json_error_response(status_code, message, error_type=None):
    """
    Helper function to create a JSON error response.
    Includes an 'error' type field (e.g., 'Client Error', 'Server Error').
    """
    payload = {'message': message}
    if error_type:
        payload['error'] = error_type
    else: # Infer from status code if not provided
        if 400 <= status_code < 500:
            payload['error'] = 'Client Error'
        elif 500 <= status_code < 600:
            payload['error'] = 'Server Error'
        else:
            payload['error'] = 'Unknown Error' # Or handle as needed

    # Adding status_code to the payload itself can be redundant if it's in HTTP status,
    # but can be useful for clients. Let's keep it simple for now.
    # payload['status_code'] = status_code

    response = jsonify(payload)
    response.status_code = status_code
    return response

# Error handlers will be registered in pakmo/api/__init__.py using this function.
