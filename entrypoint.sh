#!/bin/sh
# Use sh for wider compatibility in slim images, though bash specific features are not used here.
set -e # Exit immediately if a command exits with a non-zero status.

# Variables for DB readiness check (currently conceptual, relying on Docker Compose healthcheck)
# DB_HOST="${POSTGRES_HOST:-db}" # Example of using ENV var with default
# DB_PORT="${POSTGRES_PORT:-5432}"
# MAX_RETRIES=30
# RETRY_INTERVAL=3
# CURRENT_RETRY=0

echo "Entrypoint: Script started."

# --- Wait for Database (Conceptual - Primary check is Docker Compose healthcheck) ---
# The Docker Compose 'depends_on' with 'condition: service_healthy' for the 'db' service
# is the primary mechanism for ensuring the database is ready before this app container starts.
# However, even after the DB service is "healthy" (accepting connections), the database
# instance inside might take a few more seconds to be fully ready for application connections
# or for Alembic to run migrations.
# A short delay here can be a simple way to accommodate this, or a loop that actively
# tries to connect (e.g. using pg_isready or a small Python script) would be more robust.

# For now, let's add a small delay as a pragmatic step.
# In a production setup, a more active check is recommended if issues arise.
echo "Entrypoint: Allowing a brief moment for services to fully initialize post-healthcheck..."
sleep 3 # Adjust as needed, or replace with active check

# --- Run Database Migrations ---
echo "Entrypoint: Activating virtual environment for Flask commands..."
# Source the activate script to make flask command available if it's in the venv
# This is crucial if flask and its extensions were installed only in the venv.
if [ -f /opt/venv/bin/activate ]; then
    . /opt/venv/bin/activate
    echo "Entrypoint: Virtual environment activated."
else
    echo "Entrypoint: WARNING - Virtual environment activation script not found at /opt/venv/bin/activate. Assuming flask is in PATH."
fi

echo "Entrypoint: Running database migrations (flask db upgrade)..."
# The FLASK_APP environment variable should be set in the Dockerfile or docker-compose.yml
# (e.g., ENV FLASK_APP="wsgi:app" or from .env file)
# The database URL (DATABASE_URL) also comes from environment variables.
flask db upgrade
echo "Entrypoint: Database migrations complete."

echo "Entrypoint: Ensuring core data (admin user, roles, permissions) is seeded..."
flask seed-core-setup
echo "Entrypoint: Core data seeding complete."

# --- Optional: Seed Initial Data ---
# If you have a Flask CLI command for seeding (e.g., 'flask seed --all'),
# you can uncomment and use it here.
# Note: 'flask seed-core-setup' already handles the essential admin/role setup.
# 'flask seed-all' would seed more extensive sample data if needed.
# echo "Entrypoint: Seeding database (if applicable)..."
# flask seed --all # Example command
# echo "Entrypoint: Database seeding complete."

# --- Execute the Main Container Command ---
# This will run the CMD specified in the Dockerfile (e.g., Gunicorn)
echo "Entrypoint: Starting main application (exec \"$@\")..."
exec "$@"
