from celery import Celery
from flask import current_app

# Global celery instance, unconfigured initially
celery = Celery(
    __name__,
    backend='redis://localhost:6379/0',  # Explicitly use /0
    broker='redis://localhost:6379/0', # Explicitly use /0
    include=['pakmo.tasks']  # Add this to help worker discover tasks
)

# Define ContextTask globally, inheriting from celery.Task
# This ensures that when tasks are decorated, they use this as a base if it's set
# on the celery instance by then.
class ContextTask(celery.Task):
    abstract = True
    _flask_app = None  # To store the Flask app instance

    def __call__(self, *args, **kwargs):
        # Try to use current_app if ContextTask._flask_app is not set
        # This might happen if make_celery wasn't called in the worker's process
        # or if the task is called in a weird context.
        app_context_source = ContextTask._flask_app or current_app._get_current_object()

        if app_context_source:
            with app_context_source.app_context():
                return self.run(*args, **kwargs)
        else:
            # This case should ideally not be hit if make_celery has been called.
            # print("Warning: ContextTask called without Flask app context.")
            return self.run(*args, **kwargs)

def make_celery(app):
    """
    Configures the Celery instance with the Flask application.
    This should be called when the Flask app is created.
    """
    celery.main = app.import_name
    # These should already be set by app.config.setdefault in create_app
    # but getting them here ensures Flask config is the source of truth at runtime.
    celery.conf.broker_url = app.config.get('CELERY_BROKER_URL', 'redis://localhost:6379/0')
    celery.conf.result_backend = app.config.get('CELERY_RESULT_BACKEND', 'redis://localhost:6379/0')
    celery.conf.update(app.config) # Apply other celery settings from Flask config

    celery.Task = ContextTask
    ContextTask._flask_app = app

    return celery

# Instructions for running a Celery worker:
# 1. Ensure Redis server is running.
# 2. Open a new terminal in the project root.
# 3. Run the Celery worker using a command like:
#    celery -A pakmo.celery_app.celery worker -l info
#    (This command points to the `celery` instance in *this* file)
#
#    The `pakmo/__init__.py` should call `make_celery(app)` to ensure that this
#    global `celery` instance is configured with the Flask app's settings
#    before any tasks are sent from Flask. The worker, by importing
#    `pakmo.celery_app.celery`, gets this same instance. The `include=['pakmo.tasks']`
#    directive helps the worker discover tasks defined in `pakmo.tasks`.
