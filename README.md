# Pakmo - eLearning Analytics and Reporting Platform

## Overview

Pakmo is a comprehensive eLearning platform designed to provide insightful analytics, detailed reporting, and a user-friendly interface for managing courses, students, and their progress. It features role-based access control, multi-language support, and background task processing for a robust and scalable experience. The platform aims to help educators and administrators track engagement, identify students needing support, and understand overall educational performance.

## Features Implemented

*   **User Authentication & Roles:** Secure user registration and login, with distinct roles (Admin, Student, Teacher - though Teacher role not fully utilized yet).
*   **Database Management:** Uses Flask-SQLAlchemy with PostgreSQL and Flask-Migrate for database schema management. Default local setup simplified to SQLite.
*   **Multi-language Support:** Internationalization using Flask-Babel, supporting English, French, Spanish, and Haitian Creole (via workaround).
*   **CSV Data Imports:**
    *   User Import: Admins can import users from CSV files.
    *   Course Progress Import: Admins can import student progress for courses from CSV files (delete and reload logic).
*   **Background Tasks:** Celery with Redis for handling asynchronous tasks like CSV processing.
*   **Dynamic Enrollment Properties:** `Enrollment` model includes dynamic properties to calculate `total_activities`, `completed_activities_count`, `progress_percentage`, `last_activity_date`, `activity_gap`, and `status`.
*   **Query Helpers:** Utility functions for fetching student data based on activity gap, progress, and course completion.
*   **CLI Commands:** Includes a `flask create-admin` command for initial admin user setup.
*   **Comprehensive API:**
    *   Endpoints for Courses (list, detail, activity summary, activity timing stats, leaderboard).
    *   Endpoints for Students (list with filters, detail including enrollments and contact history).
    *   Endpoints for Departments (list, detail with user list and aggregated student stats, performance summary).
    *   Endpoints for Trends (enrollments, completions over time).
    *   Endpoints for Contact Log creation.
    *   JSON error handling for API routes.
*   **Reporting System:**
    *   API endpoints to generate downloadable PDF and DOCX reports for:
        *   Contact Logs (with filtering).
        *   Student Progress.
        *   Course Completions.
        *   Department Summary.
    *   Base report generation classes and generator functions.
*   **Interactive Dashboards:**
    *   Course Performance Dashboard: Overview, activity summary, student list, links to health/leaderboard.
    *   Student Detail Dashboard: Individual student information and all their course enrollments/progress.
    *   Action Needed Dashboard: Lists students with significant activity gaps, with options to log contact and link to WhatsApp.
    *   Course Health Dashboard: Visualizes average time between activity completions.
    *   Department List & Performance Dashboard: Overview of departments, and detailed view with user list and course engagement stats/chart.
    *   Department Comparison Dashboard: Compares key performance indicators across departments.
    *   Platform Trends Dashboard: Visualizes new enrollments and course completions over time.
    *   Reporting Dashboard: UI for generating various reports with filters.
*   **Deployment:**
    *   Docker and Docker Compose setup for development and production-like environment.
    *   Gunicorn for WSGI server.
    *   Nginx as a reverse proxy.
    *   Entrypoint script for automatic database migrations.

## Technology Stack

*   **Backend:** Python, Flask, Click (for CLI)
*   **Database:** PostgreSQL (for Docker/production), SQLite (default for non-Docker local setup)
*   **ORM:** Flask-SQLAlchemy, Alembic (for migrations via Flask-Migrate)
*   **Task Queue:** Celery
*   **Message Broker/Result Backend:** Redis
*   **WSGI Server:** Gunicorn
*   **Web Server/Reverse Proxy:** Nginx (in Docker setup)
*   **Frontend:** HTML, Bootstrap, JavaScript, Chart.js (for dashboards)
*   **Internationalization:** Flask-Babel
*   **Forms:** Flask-WTF
*   **Authentication:** Flask-Login
*   **Reporting:** ReportLab (for PDF), python-docx (for DOCX)
*   **Containerization:** Docker, Docker Compose
*   **Utilities:** python-dateutil

## Prerequisites

*   **Common:** Git
*   **For Non-Docker (Manual) Setup:**
    *   Python 3.9+ (project tested with 3.9 in Docker, dev environment might use higher).
    *   `pip` (Python package installer).
    *   `venv` (for creating virtual environments).
    *   **Database:** By default, this setup uses SQLite, which requires no separate server installation. The database file will be created automatically in an `instance` folder at the project root. If you prefer to use PostgreSQL (for a setup closer to production), you will need a PostgreSQL server installed and running (see 'Advanced Non-Docker: Using PostgreSQL' section below).
    *   **Redis Server:** A Redis server is required for Celery task processing (e.g., CSV imports). Ensure it's installed and running.
*   **For Docker-Based Setup:**
    *   Docker Desktop (Windows/Mac) or Docker Engine & Docker Compose (Linux).

## Local Development Setup

### 1. Cloning the Repository
```bash
git clone <repository_url> # Replace <repository_url> with the actual URL
cd <project_directory_name>
```

### 2. Environment Variables
*   Copy the example environment file `.env.example` to a new file named `.env`:
    ```bash
    cp .env.example .env
    ```
*   Open the `.env` file and **edit the variables as needed**. Key variables:
    *   `SECRET_KEY`: **Critical for security.** Generate a strong, random key (e.g., using `python -c 'import secrets; print(secrets.token_hex(24))'`).
    *   `FLASK_APP`: Should be `wsgi:app`.
    *   `FLASK_ENV`: Set to `development` for development features (like debug mode).
    *   `DEBUG`: Set to `True` for development.
    *   **`DATABASE_URL`**: Defines the connection string for your database.
        *   For **Docker setup**, this points to the PostgreSQL service: `DATABASE_URL=postgresql://course_user:course_password@db:5432/course_db` (ensure `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` in `.env` match these).
        *   For **Non-Docker setup using the default SQLite database**, you can **remove or comment out this line** in your `.env` file. The application will then automatically create and use `pakmo_app.db` in an `instance` folder at the project root.
        *   For **Non-Docker setup using PostgreSQL**, ensure this line is present and correctly points to your local PostgreSQL server (e.g., `DATABASE_URL=postgresql://your_local_user:your_local_password@localhost:5432/your_local_db_name`).
    *   **Redis (`REDIS_URL`):**
        *   For **Docker setup**: `REDIS_URL=redis://redis:6379/0` (service name `redis`).
        *   For **Non-Docker setup**: `REDIS_URL=redis://localhost:6379/0` (ensure your local Redis is running).
    *   **Celery (`CELERY_BROKER_URL`, `CELERY_RESULT_BACKEND`):**
        *   These typically use the same value as `REDIS_URL`.
    *   `APP_LOGO_PATH_FOR_REPORTS`: Optional path to a logo file for reports.

### 3. Option A: Docker-Based Setup (Recommended)

This is the easiest way to get all services (app, database, redis, celery worker, nginx) running with consistent environments.

*   **Build and Start Services:**
    ```bash
    docker-compose build  # Only needed initially or if Dockerfile/requirements change
    docker-compose up -d  # Starts services in detached mode
    ```
*   **Accessing the Application:**
    *   Open your browser and go to: `http://localhost` (Nginx serves on port 80 by default, proxying to the app).
*   **Database Migrations:**
    *   Migrations are handled automatically by the `entrypoint.sh` script when the `app` container starts. It runs `flask db upgrade`. You can view migration logs: `docker-compose logs app`.
*   **Creating an Initial Admin User:**
    *   Use the `flask create-admin` command. Run this command after the services are up and the database migrations have completed.
    *   **Command format:**
        ```bash
        docker-compose exec app flask create-admin <email> <first_name> <last_name> <password> --department_name="<Your Desired Department Name>"
        ```
    *   **Example:**
        ```bash
        docker-compose exec app flask create-admin admin@example.com Admin User yoursecurepassword --department_name="Administration"
        ```
    *   **Parameters:**
        *   `<email>`: Email address for the admin account.
        *   `<first_name>`: First name of the admin.
        *   `<last_name>`: Last name of the admin.
        *   `<password>`: Password for the admin account.
        *   `--department_name="<Your Desired Department Name>"`: (Optional) Specifies the department for the admin. Defaults to "Administration". The department will be created if it doesn't exist.
*   **Viewing Logs:**
    ```bash
    docker-compose logs -f          # View logs for all services (Ctrl+C to stop)
    docker-compose logs -f app      # View logs for the Flask app service
    docker-compose logs -f worker   # View logs for the Celery worker
    ```
*   **Stopping Services:**
    ```bash
    docker-compose down             # Stops and removes containers, networks, etc.
    docker-compose down -v        # Stops and removes containers, networks, AND volumes (deletes DB data)
    ```

### 4. Option B: Non-Docker Setup (Manual / Traditional)

This setup allows you to run the application directly on your machine without Docker.

*   **Prerequisites:**
    *   Python 3.9+
    *   `pip` (Python package installer)
    *   `venv` (for creating virtual environments)
    *   **Redis Server:** Celery requires a Redis server for task queuing. Ensure Redis is installed and running on its default port (6379).
        *   Linux (Debian/Ubuntu): `sudo apt update && sudo apt install redis-server`
        *   macOS (using Homebrew): `brew install redis && brew services start redis`
        *   Windows: Refer to official Redis documentation for installation options (e.g., WSL or Memurai).

*   **Setup Steps:**

    1.  **Create and Activate Python Virtual Environment:**
        Open your terminal in the project root directory and run:
        ```bash
        python3 -m venv venv
        source venv/bin/activate  # On Windows: venv\Scripts\activate
        ```

    2.  **Install Dependencies:**
        With the virtual environment activated, install the required Python packages:
        ```bash
        pip install -r requirements.txt
        ```
        *(Note: This will also install `python-dotenv`, which helps Flask automatically load variables from a `.env` file if you set `FLASK_APP` and `FLASK_ENV` there or use `flask run` which loads it by default in development.)*

    3.  **Configure Environment Variables (`.env` file):**
        *   Copy the example environment file:
            ```bash
            cp .env.example .env
            ```
        *   **Edit the `.env` file:**
            *   **`SECRET_KEY`**: This is critical for security. Generate a new one:
                ```bash
                # You can run this in your terminal (with Python installed) and copy the output:
                python -c 'import secrets; print(secrets.token_hex(24))'
                ```
                Replace `your_very_secret_flask_key_here_please_change_me` with the generated key.
            *   **`FLASK_APP`**: Ensure it's `wsgi:app`.
            *   **`FLASK_ENV`**: Set to `development`.
            *   **`DEBUG`**: Set to `True`.
            *   **`DATABASE_URL`**:
                *   For the **default SQLite setup** (easiest for local dev): **Comment out or remove** the existing `DATABASE_URL` line. The application will automatically create `instance/pakmo_app.db`.
                    ```
                    # DATABASE_URL=postgresql://course_user:course_password@db:5432/course_db
                    ```
                *   For **PostgreSQL setup**, see the "Advanced Non-Docker: Using PostgreSQL" section below.
            *   **Redis Configuration**: Ensure these point to your local Redis instance:
                ```
                REDIS_URL=redis://localhost:6379/0
                CELERY_BROKER_URL=redis://localhost:6379/0
                CELERY_RESULT_BACKEND=redis://localhost:6379/0
                ```
            *   Review other variables like `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` (these are mainly for Docker but good to be aware of) and `APP_LOGO_PATH_FOR_REPORTS`.

    4.  **Initialize Database & Apply Migrations:**
        Ensure your virtual environment is active and `FLASK_APP=wsgi:app` is effectively set (either in `.env` or exported). Then run:
        ```bash
        flask db upgrade
        ```
        This will create the SQLite database file (e.g., `instance/pakmo_app.db`) if it doesn't exist and apply all database migrations.

    5.  **Create an Initial Admin User:**
        After database setup, create an administrator account:
        ```bash
        flask create-admin <your_email> <your_first_name> <your_last_name> <your_password> --department_name="Administration"
        ```
        Replace placeholders with your desired admin credentials. The department "Administration" will be created if it doesn't exist.
        **Example:**
        ```bash
        flask create-admin admin@example.com Admin User securepass123 --department_name="Administration"
        ```

    6.  **Running the Flask Application (Development Server):**
        ```bash
        flask run --host=0.0.0.0 --port=5000
        ```
        *(Flask will typically pick up `FLASK_APP` and `FLASK_ENV=development` from the `.env` file automatically if `python-dotenv` is installed, or if they are exported in your shell.)*
        Access the application at `http://localhost:5000`.

    7.  **Running the Celery Worker (for background tasks like CSV imports):**
        *   Open a **new terminal window/tab**.
        *   Activate the virtual environment: `source venv/bin/activate` (or `venv\Scripts\activate` on Windows).
        *   Ensure your Redis server (from Prerequisites) is running.
        *   Run the Celery worker:
            ```bash
            celery -A pakmo.celery_app.celery worker -l info -Q default,notifications
            ```

### 5. Advanced Non-Docker: Using PostgreSQL

If you wish to run the application with PostgreSQL locally (to more closely mirror the Docker or production setup):

1.  Ensure you have PostgreSQL installed and running. You can find installation guides at [postgresql.org](https://www.postgresql.org/download/).
2.  Create a database (e.g., `pakmo_dev_db`) and a user/role (e.g., `pakmo_user` with a password) for the application in PostgreSQL. Grant necessary privileges to this user on the database.
3.  Set the `DATABASE_URL` in your `.env` file to point to your PostgreSQL database, for example:
    `DATABASE_URL=postgresql://pakmo_user:your_password@localhost:5432/pakmo_dev_db`
4.  Then run `flask db upgrade` as described in the main Non-Docker setup to apply migrations to your PostgreSQL database. All other steps (virtual environment, dependencies, running the app, Celery worker) remain the same.

## Running Tests

*   **Using Docker:**
    ```bash
    docker-compose exec app python -m unittest discover -s tests
    ```
*   **Non-Docker (Manual):**
    *   Ensure your virtual environment is activated.
    *   It's recommended to use a separate test database. You can configure this by setting `FLASK_CONFIG=testing` in your `.env` file or as an environment variable. Ensure your `config.py` has a `TestingConfig` class that sets `SQLALCHEMY_DATABASE_URI` to a test database (e.g., a separate PostgreSQL test DB or an in-memory SQLite like `sqlite:///:memory:`). The current test setup in `tests/*.py` might default to an in-memory SQLite if `TestingConfig` is used.
    ```bash
    python -m unittest discover -s tests
    ```

## Translations (Flask-Babel)

If you add or modify any user-facing text in templates (`.html` files) or Python code (`_('text')`, `gettext('text')`):

1.  **Extract strings into `.pot` file:**
    ```bash
    # Ensure venv is active if not using Docker
    pybabel extract -F babel.cfg -o messages.pot .
    ```
2.  **Update language files (`.po`):**
    ```bash
    pybabel update -i messages.pot -d pakmo/translations
    ```
3.  **Manually translate** new/updated strings in each `pakmo/translations/<lang>/LC_MESSAGES/messages.po` file.
4.  **Compile translations into `.mo` files:**
    ```bash
    pybabel compile -d pakmo/translations
    ```

## Reporting Feature

*   Access the reporting dashboard via the "Reporting" link in the main navigation (visible to admins).
*   This dashboard allows users to select filters and generate reports (e.g., Contact Log, Student Progress, Course Completions, Department Summary) in PDF or DOCX format.
*   The reports are generated via API calls and downloaded by the browser.

## Deployment Notes (Production Considerations)

*   **WSGI Server:** Gunicorn is configured via `gunicorn.conf.py` and used in the `Dockerfile`.
*   **Environment:** Set `FLASK_ENV=production` and `DEBUG=False` in your production `.env` file or environment variables.
*   **Database & Redis:** Use managed, robust instances of PostgreSQL and Redis in production. Ensure `DATABASE_URL` and `REDIS_URL` point to these production services.
*   **Static Files:** For optimal performance, configure Nginx (or your chosen web server/CDN) to serve static files directly from a collected static volume rather than proxying to Flask/Gunicorn. The provided `nginx.conf` has comments on this.
*   **Environment Variables:** Manage sensitive information (like `SECRET_KEY`, `DATABASE_URL`, API keys) securely using your deployment platform's environment variable management system. Do not commit production `.env` files or secrets to version control.
*   **Celery Workers:** Ensure Celery workers are appropriately scaled, monitored, and managed in a production environment (e.g., using Supervisor, systemd, or a container orchestration platform).
*   **HTTPS:** Configure Nginx or your load balancer to handle HTTPS termination and secure communication.
*   **Logging:** Configure Gunicorn and Flask logging to output to appropriate locations or a centralized logging service in production.
