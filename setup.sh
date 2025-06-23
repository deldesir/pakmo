#!/bin/bash

# Exit immediately if a command exits with a non-zero status.
set -e

echo "Starting Pakmo Non-Docker Development Environment Setup..."
echo "--------------------------------------------------------"

# --- Helper Functions ---
check_command() {
    if ! command -v "$1" &> /dev/null; then
        echo "Error: $1 is not installed or not in PATH."
        return 1
    fi
    return 0
}

# --- 1. Check Prerequisites ---
echo "Step 1: Checking prerequisites..."

# Check Python 3.9+
echo -n "Checking for Python 3.9+... "
if check_command python3; then
    PYTHON_VERSION=$(python3 -V 2>&1 | awk '{print $2}')
    PYTHON_MAJOR=$(echo "$PYTHON_VERSION" | cut -d. -f1)
    PYTHON_MINOR=$(echo "$PYTHON_VERSION" | cut -d. -f2)
    if [ "$PYTHON_MAJOR" -lt 3 ] || ([ "$PYTHON_MAJOR" -eq 3 ] && [ "$PYTHON_MINOR" -lt 9 ]); then
        echo "Failed. Found Python $PYTHON_VERSION. Version 3.9 or higher is required."
        echo "Please install or update Python 3.9+ and try again."
        exit 1
    else
        echo "OK (Found Python $PYTHON_VERSION)"
    fi
else
    echo "Failed. python3 command not found."
    echo "Please install Python 3.9+ and ensure it's in your PATH."
    exit 1
fi

# Check venv
echo -n "Checking for Python venv module... "
if python3 -m venv --help &> /dev/null; then
    echo "OK"
else
    echo "Failed. Python venv module not found or not functional."
    echo "This module is usually included with Python. Please check your Python installation."
    exit 1
fi
# Removed Redis check as Celery is no longer a core dependency.
# echo -n "Checking for Redis server... "
# if check_command redis-cli && redis-cli ping &> /dev/null; then
#     echo "OK (Redis server is running)"
# elif check_command redis-server; then
#     echo "Warning: redis-cli ping failed, but redis-server command exists."
#     echo "Please ensure Redis server is running. You can typically start it with 'redis-server' or 'systemctl start redis'."
#     read -p "Do you want to continue anyway? (y/N): " choice
#     if [[ ! "$choice" =~ ^[Yy]$ ]]; then
#         exit 1
#     fi
# else
#     echo "Failed. Redis server (redis-cli or redis-server) not found or not running."
#     echo "Redis is required for Celery task processing."
#     echo "Installation instructions:"
#     echo "  Linux (Debian/Ubuntu): sudo apt update && sudo apt install redis-server"
#     echo "  macOS (using Homebrew): brew install redis && brew services start redis"
#     echo "  Windows: Refer to official Redis documentation (e.g., WSL or Memurai)."
#     echo "Please install and start Redis, then re-run this script."
#     exit 1
# fi
echo "Prerequisites check complete (Redis check skipped)."
echo ""

# --- 2. Create Virtual Environment ---
VENV_DIR="venv"
echo "Step 2: Creating Python virtual environment..."
if [ -d "$VENV_DIR" ]; then
    echo "Virtual environment '$VENV_DIR' already exists."
    # read -p "Do you want to remove and recreate it? (y/N): " recreate_venv
    # Defaulting to yes
    recreate_venv="y"
    if [[ "$recreate_venv" =~ ^[Yy]$ ]]; then
        echo "Removing existing virtual environment..."
        rm -rf "$VENV_DIR"
        python3 -m venv "$VENV_DIR"
        echo "Virtual environment created."
    else
        echo "Using existing virtual environment."
    fi
else
    python3 -m venv "$VENV_DIR"
    echo "Virtual environment created."
fi

# Activate virtual environment
# shellcheck source=/dev/null
source "$VENV_DIR/bin/activate"
echo "Virtual environment activated."
echo ""

# --- 3. Install Dependencies ---
echo "Step 3: Installing Python dependencies from requirements.txt..."
if [ -f "requirements.txt" ]; then
    pip install -r requirements.txt
    echo "Dependencies installed."
else
    echo "Error: requirements.txt not found. Make sure you are in the project root directory."
    exit 1
fi
echo ""

# --- 4. Configure .env file ---
echo "Step 4: Configuring .env file..."
ENV_FILE=".env"
ENV_EXAMPLE_FILE=".env.example"

if [ ! -f "$ENV_EXAMPLE_FILE" ]; then
    echo "Error: $ENV_EXAMPLE_FILE not found. Cannot create .env file."
    exit 1
fi

if [ -f "$ENV_FILE" ]; then
    echo ".env file already exists."
    # read -p "Do you want to overwrite it with values from $ENV_EXAMPLE_FILE and interactive prompts? (y/N): " overwrite_env
    # Defaulting to yes
    overwrite_env="y"
    if [[ "$overwrite_env" =~ ^[Yy]$ ]]; then
        cp "$ENV_EXAMPLE_FILE" "$ENV_FILE"
        echo ".env file overwritten with example."
    else
        echo "Skipping .env configuration. Please ensure your existing .env is correctly configured."
        # Skip to database migration if user doesn't want to overwrite
        echo ""
        echo "Step 5: Initializing database and applying migrations..."
        if ! command -v flask &> /dev/null; then
             echo "Error: flask command not found. Make sure dependencies were installed correctly and venv is active."
             exit 1
        fi
        flask db upgrade
        echo "Database migrations applied."
        echo ""
        echo "--------------------------------------------------------"
        echo "Setup Complete (using existing .env)!"
        echo "--------------------------------------------------------"
        echo ""
        echo "Next Steps:"
        echo "1. Activate virtual environment (if not already): source $VENV_DIR/bin/activate"
        echo "2. Create an admin user (if you haven't already):"
        echo "   flask create-admin <your_email> <first_name> <last_name> <password> --department_name=\"Administration\""
        echo "3. Run the Flask application (in one terminal):"
        echo "   flask run --host=0.0.0.0 --port=5000"
        echo "4. Run the Celery worker (in another terminal, after activating venv):"
        echo "   celery -A pakmo.celery_app.celery worker -l info -Q default,notifications"
        exit 0
    fi
else
    cp "$ENV_EXAMPLE_FILE" "$ENV_FILE"
    echo ".env file created from $ENV_EXAMPLE_FILE."
fi

echo "Please provide the following configurations for your .env file:"

# SECRET_KEY
echo -n "Generating SECRET_KEY... "
SECRET_KEY=$(python3 -c 'import secrets; print(secrets.token_hex(24))')
# Escape special characters for sed
CLEAN_SECRET_KEY=$(printf '%s\n' "$SECRET_KEY" | sed -e 's/[\/&]/\\&/g')
sed -i.bak "s|^SECRET_KEY=.*|SECRET_KEY=$CLEAN_SECRET_KEY|" "$ENV_FILE" && rm "${ENV_FILE}.bak"
echo "OK"

# FLASK_APP
sed -i.bak "s|^FLASK_APP=.*|FLASK_APP=wsgi:app|" "$ENV_FILE" && rm "${ENV_FILE}.bak"
echo "FLASK_APP set to wsgi:app."

# FLASK_ENV
sed -i.bak "s|^FLASK_ENV=.*|FLASK_ENV=development|" "$ENV_FILE" && rm "${ENV_FILE}.bak"
echo "FLASK_ENV set to development."

# DEBUG
sed -i.bak "s|^DEBUG=.*|DEBUG=True|" "$ENV_FILE" && rm "${ENV_FILE}.bak"
echo "DEBUG set to True."

# DATABASE_URL
echo "Database Configuration:"
echo "The application can use SQLite (default, easy setup) or PostgreSQL."
# read -p "Do you want to use SQLite? (Y/n): " use_sqlite
# Defaulting to SQLite
use_sqlite="Y"
if [[ "$use_sqlite" =~ ^[Nn]$ ]]; then
    echo "You chose PostgreSQL. Please ensure PostgreSQL is installed and a database/user is created."
    DEFAULT_DB_URL="postgresql://course_user:course_password@localhost:5432/course_db"
    read -p "Enter your PostgreSQL DATABASE_URL (e.g., postgresql://user:pass@host:port/dbname) [default: $DEFAULT_DB_URL]: " db_url
    DB_URL=${db_url:-$DEFAULT_DB_URL}
    # Escape special characters for sed
    CLEAN_DB_URL=$(printf '%s\n' "$DB_URL" | sed -e 's/[\/&]/\\&/g')
    if grep -q "^DATABASE_URL=" "$ENV_FILE"; then
        sed -i.bak "s|^DATABASE_URL=.*|DATABASE_URL=$CLEAN_DB_URL|" "$ENV_FILE" && rm "${ENV_FILE}.bak"
    else
        echo "DATABASE_URL=$CLEAN_DB_URL" >> "$ENV_FILE"
    fi
    echo "DATABASE_URL set to: $DB_URL"
else
    # Comment out DATABASE_URL for SQLite
    if grep -q "^DATABASE_URL=" "$ENV_FILE"; then
        sed -i.bak "s|^DATABASE_URL=.*|# DATABASE_URL=postgresql://course_user:course_password@db:5432/course_db # Using SQLite, this is commented out|" "$ENV_FILE" && rm "${ENV_FILE}.bak"
    else
        echo "# DATABASE_URL=postgresql://course_user:course_password@db:5432/course_db # Using SQLite, this is commented out" >> "$ENV_FILE"
    fi
    # Also comment out POSTGRES specific variables if they exist as they are not needed for SQLite
    sed -i.bak "s|^POSTGRES_USER=.*|# POSTGRES_USER=course_user|" "$ENV_FILE" && rm -f "${ENV_FILE}.bak"
    sed -i.bak "s|^POSTGRES_PASSWORD=.*|# POSTGRES_PASSWORD=course_password|" "$ENV_FILE" && rm -f "${ENV_FILE}.bak"
    sed -i.bak "s|^POSTGRES_DB=.*|# POSTGRES_DB=course_db|" "$ENV_FILE" && rm -f "${ENV_FILE}.bak"
    echo "DATABASE_URL commented out to use default SQLite (instance/pakmo_app.db)."
    echo "PostgreSQL specific variables (POSTGRES_USER, POSTGRES_PASSWORD, POSTGRES_DB) also commented out."
fi

# Redis URLs - Removed as Celery is no longer a core dependency
# DEFAULT_REDIS_URL="redis://localhost:6379/0"
# sed -i.bak "s|^REDIS_URL=.*|REDIS_URL=$DEFAULT_REDIS_URL|" "$ENV_FILE" && rm -f "${ENV_FILE}.bak"
# sed -i.bak "s|^CELERY_BROKER_URL=.*|CELERY_BROKER_URL=$DEFAULT_REDIS_URL|" "$ENV_FILE" && rm -f "${ENV_FILE}.bak"
# sed -i.bak "s|^CELERY_RESULT_BACKEND=.*|CELERY_RESULT_BACKEND=$DEFAULT_REDIS_URL|" "$ENV_FILE" && rm -f "${ENV_FILE}.bak"
# echo "Redis URLs (REDIS_URL, CELERY_BROKER_URL, CELERY_RESULT_BACKEND) set to $DEFAULT_REDIS_URL."
echo "Redis URL configuration skipped."

echo ".env file configuration complete."
echo ""

# --- 5. Initialize Database & Apply Migrations ---
echo "Step 5: Initializing database and applying migrations..."
if ! command -v flask &> /dev/null; then
     echo "Error: flask command not found. Make sure dependencies were installed correctly and venv is active."
     exit 1
fi
flask db upgrade
echo "Database migrations applied."
echo ""

# --- 6. Make script executable (self) ---
chmod +x setup.sh
echo "Step 6: Made setup.sh executable."
echo ""

echo "--------------------------------------------------------"
echo "Setup Complete!"
echo "--------------------------------------------------------"
echo ""
echo "Next Steps:"
echo "1. Activate virtual environment (if not already, or if you open a new terminal):"
echo "   source $VENV_DIR/bin/activate"
echo "2. Create an admin user (replace placeholders with your actual details):"
echo "   flask create-admin <your_email> <first_name> <last_name> <password> --department_name=\"Administration\""
echo "   Example: flask create-admin admin@example.com Admin User securepass123 --department_name=\"Administration\""
echo "3. Run the Flask application (in one terminal):"
echo "   flask run --host=0.0.0.0 --port=5000"
# echo "4. Run the Celery worker (in another terminal, after activating venv):"
# echo "   celery -A pakmo.celery_app.celery worker -l info -Q default,notifications"

exit 0
