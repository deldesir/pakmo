# Makefile for Pakmo Project

# Default shell
SHELL := /bin/bash
# Activate virtual environment for relevant commands
VENV_ACTIVATE := source venv/bin/activate &&
# Check if venv exists
VENV_EXISTS := test -d venv

# Phony targets (targets that are not actual files)
.PHONY: help setup env run-dev run-app test \
        translations translations-extract translations-update translations-compile \
        clean clean-venv clean-pycache clean-instance clean-pot \
        docker docker-build docker-up docker-down docker-down-v \
        docker-logs docker-logs-app \
        docker-test docker-admin docker-shell

# Default target: Show help
help:
	@echo "Pakmo Project Makefile"
	@echo "----------------------"
	@echo "Available targets:"
	@echo ""
	@echo "  Development & Setup:"
	@echo "    setup                - Run ./setup.sh to initialize the non-Docker development environment."
	@echo "    env                  - Attempt to activate the Python virtual environment in the current shell (source this: 'source <(make env))'."
	@echo "    run-dev              - Run Flask app (non-Docker)."
	@echo "    run-app              - Run Flask app only (non-Docker)."
	@echo "    test                 - Run unit tests (non-Docker)."
	@echo ""
	@echo "  Translations:"
	@echo "    translations         - Run extract, update, and compile translation steps."
	@echo "    translations-extract - Extract translatable strings to messages.pot."
	@echo "    translations-update  - Update language .po files from messages.pot."
	@echo "    translations-compile - Compile .po files to .mo files."
	@echo ""
	@echo "  Cleaning:"
	@echo "    clean                - Remove venv, pycache, instance folder, and messages.pot."
	@echo "    clean-venv           - Remove the Python virtual environment (venv/)."
	@echo "    clean-pycache        - Remove Python cache files (__pycache__, *.pyc)."
	@echo "    clean-instance       - Remove the instance/ folder (contains SQLite DB, use with caution)."
	@echo "    clean-pot            - Remove messages.pot file."
	@echo ""
	@echo "  Docker Operations:"
	@echo "    docker               - Build and start Docker services (equivalent to docker-build then docker-up)."
	@echo "    docker-build         - Build Docker images."
	@echo "    docker-up            - Start Docker services in detached mode."
	@echo "    docker-down          - Stop and remove Docker containers, networks."
	@echo "    docker-down-v        - Stop and remove Docker containers, networks, AND volumes (deletes DB data!)."
	@echo "    docker-logs          - Follow logs for all Docker services (primarily app and db)."
	@echo "    docker-logs-app      - Follow logs for the Flask app Docker service."
	@echo "    docker-test          - Run unit tests inside the Docker 'app' service."
	@echo "    docker-admin         - Show command to create an admin user in Docker (fill in details)."
	@echo "    docker-shell         - Open a bash shell inside the 'app' Docker container."
	@echo "    docker-backup        - Create a backup using Docker 'app' service."
	@echo "    docker-restore       - Restore from a backup using Docker 'app' service (prompts for filename)."
	@echo ""
	@echo "  Backup & Restore (Non-Docker):"
	@echo "    backup               - Create a backup (non-Docker)."
	@echo "    restore              - Restore from a backup (non-Docker, prompts for filename)."
	@echo ""

# --- Development & Setup ---
setup:
	@if [ -f ./setup.sh ]; then \
		echo "Running ./setup.sh to initialize non-Docker environment..."; \
		bash ./setup.sh; \
	else \
		echo "Error: setup.sh not found. Please ensure it's in the project root."; \
		exit 1; \
	fi

env:
	@echo "To activate the virtual environment, run:"
	@echo "source venv/bin/activate"
	@echo "(This command just prints the instruction as 'make' cannot alter the current shell's environment directly)"

run-app:
	@if ! $(VENV_EXISTS); then \
		echo "Virtual environment 'venv' not found. Please run 'make setup' first."; \
		exit 1; \
	fi
	@echo "Starting Flask development server on http://localhost:5000 ..."
	@echo "Make sure 'venv' is activated in your shell, or run this command directly:"
	@echo "source venv/bin/activate && flask run --host=0.0.0.0 --port=5000"
	@$(VENV_ACTIVATE) flask run --host=0.0.0.0 --port=5000

# Removed run-worker target as Celery is no longer used.

run-dev:
	@echo "To run the development server:"
	@echo "1. Open a terminal."
	@echo "2. Run: make run-app"
	@echo "Alternatively, activate venv (source venv/bin/activate) and run command manually:"
	@echo "   flask run --host=0.0.0.0 --port=5000"

test:
	@if ! $(VENV_EXISTS); then \
		echo "Virtual environment 'venv' not found. Please run 'make setup' first."; \
		exit 1; \
	fi
	@echo "Running tests (non-Docker)..."
	@$(VENV_ACTIVATE) python -m unittest discover -s tests

# --- Translations ---
translations-extract:
	@if ! $(VENV_EXISTS); then \
		echo "Virtual environment 'venv' not found. Please run 'make setup' first."; \
		exit 1; \
	fi
	@echo "Extracting translatable strings to messages.pot..."
	@$(VENV_ACTIVATE) pybabel extract -F babel.cfg -o messages.pot .

translations-update: translations-extract # Ensure pot is up-to-date
	@if ! $(VENV_EXISTS); then \
		echo "Virtual environment 'venv' not found. Please run 'make setup' first."; \
		exit 1; \
	fi
	@echo "Updating language .po files from messages.pot..."
	@$(VENV_ACTIVATE) pybabel update -i messages.pot -d pakmo/translations

translations-compile:
	@if ! $(VENV_EXISTS); then \
		echo "Virtual environment 'venv' not found. Please run 'make setup' first."; \
		exit 1; \
	fi
	@echo "Compiling .po files to .mo files..."
	@$(VENV_ACTIVATE) pybabel compile -d pakmo/translations

translations: translations-extract translations-update translations-compile
	@echo "All translation steps (extract, update, compile) completed."

# --- Cleaning ---
clean-venv:
	@echo "Removing Python virtual environment (venv/)..."
	@rm -rf venv

clean-pycache:
	@echo "Removing Python cache files (__pycache__, *.pyc)..."
	@find . -type d -name "__pycache__" -exec rm -rf {} +
	@find . -type f -name "*.pyc" -delete
	@find . -type f -name "*~" -delete # remove editor backup files

clean-instance:
	@read -p "Are you sure you want to delete the 'instance/' folder? This may contain your SQLite database. (y/N): " choice; \
	if [[ "$$choice" =~ ^[Yy]$$ ]]; then \
		echo "Removing instance/ folder..."; \
		rm -rf instance; \
	else \
		echo "Skipped removing instance/ folder."; \
	fi

clean-pot:
	@echo "Removing messages.pot..."
	@rm -f messages.pot

clean: clean-venv clean-pycache clean-pot
	@echo "Running 'make clean-instance' to potentially remove SQLite database..."
	@$(MAKE) clean-instance # Call clean-instance separately to ensure prompt is shown
	@echo "Cleaning complete. Consider running 'make clean-instance' separately if you want to remove the SQLite DB."


# --- Docker Operations ---
docker-build:
	@echo "Building Docker images..."
	@docker-compose build

docker-up:
	@echo "Starting Docker services in detached mode..."
	@docker-compose up -d

docker: docker-build docker-up
	@echo "Docker images built and services started."

docker-down:
	@echo "Stopping and removing Docker containers, networks..."
	@docker-compose down

docker-down-v:
	@echo "Stopping and removing Docker containers, networks, AND VOLUMES (this will delete database data!)..."
	@docker-compose down -v

docker-logs:
	@echo "Following logs for all Docker services (Ctrl+C to stop)..."
	@docker-compose logs -f

docker-logs-app:
	@echo "Following logs for the Flask app Docker service (Ctrl+C to stop)..."
	@docker-compose logs -f app

# Removed docker-logs-worker as Celery worker service is no longer primary
# (assuming docker-compose.yml will also be updated to remove worker service if not needed otherwise)

docker-test:
	@echo "Running unit tests inside the Docker 'app' service..."
	@docker-compose exec app python -m unittest discover -s tests

docker-admin:
	@echo "To create an admin user within the Docker environment, run:"
	@echo "docker-compose exec app flask create-admin <email> <first_name> <last_name> <password> --department_name=\"<Your Desired Department Name>\""
	@echo "Example:"
	@echo "docker-compose exec app flask create-admin admin@example.com Admin User yoursecurepassword --department_name=\"Administration\""

docker-shell:
	@echo "Opening a bash shell inside the 'app' Docker container..."
	@docker-compose exec app bash

docker-backup:
	@echo "Creating backup using Docker 'app' service..."
	@docker-compose exec app flask backup-restore backup

docker-restore:
	@read -p "Enter the full path to the backup file INSIDE THE DOCKER CONTAINER (e.g., /app/instance/backups/pakmo_backup_YYYYMMDDHHMMSS.tar.gz): " backup_file; \
	if [ -z "$$backup_file" ]; then \
		echo "No backup file specified. Aborting."; \
		exit 1; \
	fi; \
	echo "Attempting to restore from $$backup_file using Docker 'app' service..."; \
	@docker-compose exec app flask backup-restore restore "$$backup_file"

# --- Backup & Restore (Non-Docker) ---
backup:
	@if ! $(VENV_EXISTS); then \
		echo "Virtual environment 'venv' not found. Please run 'make setup' first."; \
		exit 1; \
	fi
	@echo "Creating backup (non-Docker)..."
	@$(VENV_ACTIVATE) flask backup-restore backup

restore:
	@if ! $(VENV_EXISTS); then \
		echo "Virtual environment 'venv' not found. Please run 'make setup' first."; \
		exit 1; \
	fi
	@read -p "Enter the path to the backup file: " backup_file; \
	if [ -z "$$backup_file" ]; then \
		echo "No backup file specified. Aborting."; \
		exit 1; \
	fi; \
	echo "Attempting to restore from $$backup_file (non-Docker)..."; \
	@$(VENV_ACTIVATE) flask backup-restore restore "$$backup_file"


# Default help if no target is specified
default: help
