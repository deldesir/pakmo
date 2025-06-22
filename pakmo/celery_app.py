from celery import Celery
from flask import current_app

# Global celery instance, unconfigured initially
celery = Celery(__name__, backend='redis://localhost', broker='redis://localhost')

# Define ContextTask globally, inheriting from celery.Task
# This ensures that when tasks are decorated, they use this as a base if it's set
# on the celery instance by then.
class ContextTask(celery.Task):
    abstract = True
    _flask_app = None  # To store the Flask app instance

    def __call__(self, *args, **kwargs):
        if ContextTask._flask_app:
            with ContextTask._flask_app.app_context():
                return self.run(*args, **kwargs)
        else:
            # This case should ideally not be hit if make_celery has been called.
            # Consider logging a warning or raising an error if app context is critical.
            # print("Warning: ContextTask called without Flask app context.")
            return self.run(*args, **kwargs)

def make_celery(app):
    """
    Configures the Celery instance with the Flask application.
    This should be called when the Flask app is created.
    """
    celery.main = app.import_name
    celery.conf.broker_url = app.config.get('CELERY_BROKER_URL', 'redis://localhost:6379/0')
    celery.conf.result_backend = app.config.get('CELERY_RESULT_BACKEND', 'redis://localhost:6379/0')
    celery.conf.update(app.config)

    # Set the custom task class on the celery instance.
    # Tasks decorated after this point (or if they use this instance) will use ContextTask.
    celery.Task = ContextTask

    # Store the app instance for use by ContextTask
    ContextTask._flask_app = app

    # celery.set_default() # Optional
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
