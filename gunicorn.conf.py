# gunicorn.conf.py
import multiprocessing
import os

bind = f"0.0.0.0:{os.environ.get('PORT', '5000')}"

# Number of worker processes
# workers = multiprocessing.cpu_count() * 2 + 1
# For simplicity and to avoid issues in resource-constrained CI/test envs, start with a fixed number.
# Or, use a fraction of available CPUs.
num_cpus = multiprocessing.cpu_count()
if num_cpus == 1:
    workers = 2 # At least 2 for some concurrency if possible, Gunicorn recommends 2-4 per core for sync workers often.
else:
    workers = int(num_cpus / 2) if int(num_cpus / 2) > 0 else 2


# Worker class (sync is default, good for Flask unless specific async needs within Flask itself)
worker_class = "sync"
# threads = 2 # If using gthread worker_class, typically (2-4 x workers)

# Logging
accesslog = "-"  # Log to stdout
errorlog = "-"   # Log to stderr
loglevel = os.environ.get("GUNICORN_LOG_LEVEL", "info")

# Worker timeout (seconds)
timeout = int(os.environ.get("GUNICORN_TIMEOUT", 120))

# Other settings can be added as needed:
# spew = False # Do not print Gunicorn's internal configuration at startup
# daemon = False # Do not run as daemon (good for containers)
# user = "app" # Dockerfile already handles user
# group = "app"
# preload_app = True # Load application code before the worker processes areforked.

# Example of setting environment variables for workers if needed
# raw_env = [
#     f"FLASK_CONFIG={os.environ.get('FLASK_CONFIG', 'production')}",
# ]
