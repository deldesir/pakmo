from celery import Celery
from flask import current_app # To access app context in ContextTask if app is not passed directly

# Define celery instance globally but unconfigured initially.
# It will be configured by make_celery when called from create_app.
# The main app name for Celery can be set here or dynamically.
# Using a placeholder name initially, will be updated by make_celery.
celery = Celery(__name__, backend='redis://localhost', broker='redis://localhost')

def make_celery(app):
    """
    Configures the existing Celery instance with the Flask application.
    """
    celery.main = app.import_name # Set the Celery app name to the Flask app's import name
    celery.conf.broker_url = app.config.get('CELERY_BROKER_URL', 'redis://localhost:6379/0')
    celery.conf.result_backend = app.config.get('CELERY_RESULT_BACKEND', 'redis://localhost:6379/0')
    celery.conf.update(app.config)

    class ContextTask(celery.Task):
        abstract = True
        def __call__(self, *args, **kwargs):
            # Use current_app if app passed to make_celery is the one tasks should run under
            # Or, if multiple apps, this needs more complex handling.
            # For a single app, current_app within task should work due to app_context.
            # However, the original approach of using the 'app' instance from make_celery's closure is safer.
            # Reverting to use the 'app' from the closure for ContextTask.
            # To do this, ContextTask must be defined *inside* make_celery or have 'app' passed to it.
            # The original implementation was correct in defining ContextTask inside make_celery.
            # Let's stick to that. The global celery object will be updated.

            # The issue is tasks.py needs to import 'celery' which is a Celery instance.
            # If ContextTask is defined inside make_celery, it needs to be set on the global 'celery' instance.
            print(f"ContextTask called with app: {app.name if app else 'No App'}")
            with app.app_context():
                return self.run(*args, **kwargs)

    # Re-defining ContextTask inside make_celery to capture 'app' from closure
    class NewContextTask(Celery.Task): # Inherit from Celery.Task directly
        abstract = True
        def __call__(self, *args, **kwargs):
            # print(f"NewContextTask app: {app.import_name}") # Debug
            with app.app_context():
                return self.run(*args, **kwargs)

    celery.Task = NewContextTask # Set the custom task class on the global celery instance
    # celery.set_default() # Might be needed if multiple celery apps exist.
    return celery # Return the configured global instance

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
