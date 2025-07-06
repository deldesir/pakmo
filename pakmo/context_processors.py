import datetime
from .models import GradeScaleLevel # Import the model

def utility_processor():
    """Injects utility variables and models into the template context."""
    return {
        'current_year': datetime.datetime.utcnow().year,
        'GradeScaleLevel': GradeScaleLevel # Make model available as g.GradeScaleLevel
    }
