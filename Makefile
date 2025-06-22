# Makefile for Pakmo Project

# Default shell
SHELL := /bin/bash
# Activate virtual environment for relevant commands
VENV_ACTIVATE := source venv/bin/activate &&
# Check if venv exists
VENV_EXISTS := test -d venv

# Phony targets (targets that are not actual files)
.PHONY: help setup env run-dev run-app run-worker test \
        translations translations-extract translations-update translations-compile \
        clean clean-venv clean-pycache clean-instance clean-pot \
        docker docker-build docker-up docker-down docker-down-v \
        docker-logs docker-logs-app docker-logs-worker \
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
	@echo "    run-dev              - Run Flask app and Celery worker (non-Docker, requires two terminals or backgrounding)."
	@echo "    run-app              - Run Flask app only (non-Docker)."
	@echo "    run-worker           - Run Celery worker only (non-Docker)."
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
	@echo "    docker-logs          - Follow logs for all Docker services."
	@echo "    docker-logs-app      - Follow logs for the Flask app Docker service."
	@echo "    docker-logs-worker   - Follow logs for the Celery worker Docker service."
	@echo "    docker-test          - Run unit tests inside the Docker 'app' service."
	@echo "    docker-admin         - Show command to create an admin user in Docker (fill in details)."
	@echo "    docker-shell         - Open a bash shell inside the 'app' Docker container."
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

run-worker:
	@if ! $(VENV_EXISTS); then \
		echo "Virtual environment 'venv' not found. Please run 'make setup' first."; \
		exit 1; \
	fi
	@echo "Starting Celery worker..."
	@echo "Make sure 'venv' is activated in your shell and Redis is running, or run this command directly:"
	@echo "source venv/bin/activate && celery -A pakmo.celery_app.celery worker -l info -Q default,notifications"
	@$(VENV_ACTIVATE) celery -A pakmo.celery_app.celery worker -l info -Q default,notifications

run-dev:
	@echo "To run the development server and Celery worker:"
	@echo "1. Ensure Redis is running."
	@echo "2. Open two terminal windows."
	@echo "3. In the first terminal, run: make run-app"
	@echo "4. In the second terminal, run: make run-worker"
	@echo "Alternatively, activate venv (source venv/bin/activate) and run commands manually:"
	@echo "   flask run --host=0.0.0.0 --port=5000"
	@echo "   celery -A pakmo.celery_app.celery worker -l info -Q default,notifications"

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

docker-logs-worker:
	@echo "Following logs for the Celery worker Docker service (Ctrl+C to stop)..."
	@docker-compose logs -f worker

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

# Default help if no target is specified
default: help
