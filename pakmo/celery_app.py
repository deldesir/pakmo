from celery import Celery
from flask import current_app

# Define ContextTask once
class ContextTask(Celery.Task): # Inherit from Celery.Task directly
    abstract = True
    _flask_app = None # Class variable to hold the app

    def __call__(self, *args, **kwargs):
        if ContextTask._flask_app is not None:
            with ContextTask._flask_app.app_context():
                return self.run(*args, **kwargs)
        else:
            # Fallback or error if app context is needed but not set
            # This might happen if a task is called before make_celery initializes _flask_app
            # Or if running in a context where current_app is not available/correct
            # For now, let's assume make_celery will set it.
            # A more robust solution might involve ensuring app is always available.
            # print("Warning: Flask app context not available for ContextTask")
            return self.run(*args, **kwargs) # Run without context if app not set

# Initialize Celery with this custom task class
celery = Celery(__name__, task_cls=ContextTask, backend='redis://localhost', broker='redis://localhost')

def make_celery(app):
    """
    Configures the existing Celery instance with the Flask application.
    """
    celery.main = app.import_name
    celery.conf.broker_url = app.config.get('CELERY_BROKER_URL', 'redis://localhost:6379/0')
    celery.conf.result_backend = app.config.get('CELERY_RESULT_BACKEND', 'redis://localhost:6379/0')
    celery.conf.update(app.config)

    # Set the Flask app instance on our ContextTask
    ContextTask._flask_app = app

    # celery.set_default() # Optional, if you have multiple Celery apps
    return celery

# Instructions for running a Celery worker:
# 1. Ensure Redis server is running.
# 2. Open a new terminal in the project root.
# 3. Run the Celery worker using a command like:
#    celery -A pakmo.celery_app.celery_instance worker -l info
#    (Note: 'celery_instance' would be the variable holding the Celery app
#     if initialized globally in this file or in pakmo/__init__.py and imported here.
#     A common pattern is to have:
#     from pakmo import create_app
#     flask_app = create_app()
#     celery_instance = make_celery(flask_app)
#     And then run: celery -A pakmo.celery_app.celery_instance worker -l info
#     Alternatively, if celery is initialized in __init__.py and that __init__.py
#     can be imported without circular issues for celery worker startup, it might be:
#     celery -A pakmo.celery_instance worker -l info
#    )
#    For now, we'll assume celery instance is created in __init__.py and named 'celery'.
#    So, the command would be: celery -A pakmo.celery worker -l info
#    (This assumes `pakmo/__init__.py` will have `celery = make_celery(app)`)
#
#    A more robust way for worker discovery is to have a dedicated celery.py
#    at the same level as __init__.py, which creates the celery app.
#    Example `pakmo/celery.py`:
#    from . import create_app
#    from .celery_app import make_celery
#    flask_app = create_app()
#    celery = make_celery(flask_app)
#
#    Then run worker as: celery -A pakmo.celery worker -l info
#
#    For the current structure, we will create `celery` in `pakmo/__init__.py`.
#    The worker command would be `celery -A pakmo.celery worker -l info`.
#
#    See celery documentation for more details on setting up workers.
#    You might need to adjust the -A parameter based on your final project structure
#    and how the Celery instance is exposed.
#
#    A common way to ensure the celery instance is discoverable by the worker
#    without running the full Flask app factory during worker startup (if it has side effects)
#    is to have a minimal app passed to make_celery for worker context, or ensure
#    the app factory is idempotent and cheap to call.
#
#    For this subtask, we will define `celery` in `pakmo/__init__.py`.
# Worker Command (assuming this file is discoverable as pakmo.celery_app):
# celery -A pakmo.celery_app.celery worker -l info
# The tasks.py file should also import 'celery' from this file:
# from .celery_app import celery
