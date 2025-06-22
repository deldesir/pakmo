# Stage 1: Build environment
FROM python:3.9-slim as builder

ENV PYTHONUNBUFFERED 1
ENV PYTHONDONTWRITEBYTECODE 1

WORKDIR /opt/venv

# Create virtual environment
RUN python -m venv .

# Activate virtual environment and install dependencies
COPY requirements.txt .
RUN . /opt/venv/bin/activate && pip install --no-cache-dir -r requirements.txt

# Stage 2: Production environment
FROM python:3.9-slim

ENV PYTHONUNBUFFERED 1
ENV PYTHONDONTWRITEBYTECODE 1
# FLASK_APP should point to the application factory for Gunicorn
# The factory is create_app in pakmo/__init__.py, so pakmo:create_app() is correct.
# However, often it's specified as module:callable, e.g., wsgi:app if app = create_app() in wsgi.py
# Given the wsgi.py structure: from pakmo import create_app; app = create_app()
# Gunicorn can use wsgi:app. Let's use that for clarity with wsgi.
ENV FLASK_APP="wsgi:app"
# PORT will be set by Gunicorn bind or can be an ENV for Gunicorn.
# ENV PORT 5000

# Create a non-root user and group
RUN addgroup --system app && adduser --system --ingroup app app
# USER app # Switch to non-root user later, after chown/chmod if needed for entrypoint

WORKDIR /app

# Copy virtual environment from builder stage
COPY --from=builder /opt/venv /opt/venv

# Copy application code
# Ensure correct ownership for copied files
COPY --chown=app:app ./pakmo ./pakmo
COPY --chown=app:app ./migrations ./migrations
COPY --chown=app:app ./instance ./instance
COPY --chown=app:app ./*.py ./
COPY --chown=app:app ./babel.cfg ./babel.cfg
# messages.pot is not needed for runtime. Compiled .mo files are in pakmo/translations.

# Ensure the instance folder and potentially db file are writable by the app user if SQLite is used
# This might be needed if the SQLite DB is created/modified at runtime by the 'app' user.
# RUN mkdir -p /app/instance && chown -R app:app /app/instance # Ensure instance exists and is owned by app
# If using SQLite and the DB is copied into instance/, ensure it's also chowned.

# Copy entrypoint script (before switching user if script needs root to be created/chmoded initially, then chown)
# However, better to copy as the target user if possible.
# Since WORKDIR is /app and USER will be app, this should be fine.
# Ensure entrypoint.sh is executable
COPY --chown=app:app entrypoint.sh .
RUN chmod +x ./entrypoint.sh

# Switch to non-root user
USER app

EXPOSE 5000 # Port Gunicorn will listen on

ENTRYPOINT ["./entrypoint.sh"] # Set the entrypoint

# Command to run the application using Gunicorn
# Now using gunicorn.conf.py
CMD ["/opt/venv/bin/gunicorn", "--config", "gunicorn.conf.py", "wsgi:app"]
