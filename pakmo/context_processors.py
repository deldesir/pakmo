import datetime

def inject_current_year():
    """Injects the current year into the template context."""
    return {'current_year': datetime.datetime.utcnow().year}
