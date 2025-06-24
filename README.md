# Pakmo - eLearning Analytics and Reporting Platform

## Overview

Pakmo is a comprehensive eLearning platform designed to provide insightful analytics, detailed reporting, and a user-friendly interface for managing courses, students, and their progress. It features role-based access control, multi-language support, and background task processing for a robust and scalable experience. The platform aims to help educators and administrators track engagement, identify students needing support, and understand overall educational performance.

## Features Implemented

*   **User Authentication & Roles:** Secure user registration and login, with distinct roles (Admin, Student, Teacher - though Teacher role not fully utilized yet).
*   **Database Management:** Uses Flask-SQLAlchemy with PostgreSQL and Flask-Migrate for database schema management. Default local setup simplified to SQLite.
*   **Multi-language Support:** Internationalization using Flask-Babel, supporting English, French, Spanish, and Haitian Creole (via workaround).
*   **User Management & Data Imports:**
    *   **User Editing:** Admins can edit user details (name, email, phone numbers, department, role) via the UI.
    *   **Update Users from CSV:** Admins can bulk update phone numbers for *existing* users. CSV requires 'Email' for matching, and optional 'Phone Number', 'Professional Phone Number'. Does not create users or update other fields.
    *   **Course Progress Import:** Admins can import student progress. This process will:
        *   Create new users if they don't exist (using 'Name', 'Email address', 'Department' from CSV).
        *   Create new departments if a department specified for a new user doesn't exist.
        *   Record course activity completions. This is a delete-and-reload process for progress per course.
*   **Synchronous Data Processing:** CSV imports are processed synchronously (Celery has been removed).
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
*   **For Docker-Based Setup:**
    *   Docker Desktop (Windows/Mac) or Docker Engine & Docker Compose (Linux).
    *   (Redis is no longer a direct prerequisite for the core app if Celery is removed, but the Docker setup might still include it if other services depend on it or if it's intended for caching, etc. For now, assuming its primary role was Celery).

## Local Development Setup

### 1. Quick Setup for Non-Docker Environments

We provide scripts to automate the setup process for different operating systems.

#### For Linux and macOS (using `setup.sh` and `Makefile`)

For the most straightforward non-Docker local setup on Unix-like systems, use the provided `setup.sh` script and `Makefile`.

1.  **Clone the Repository:**
    ```bash
    git clone <repository_url> # Replace <repository_url> with the actual URL
    cd <project_directory_name>
    ```
2.  **Run the Setup Script (`setup.sh`):**
    This script will check prerequisites, set up a Python virtual environment, install dependencies, guide you through `.env` configuration, and initialize the database.
    ```bash
    chmod +x setup.sh  # Ensure it's executable
    ./setup.sh
    # Or using make:
    make setup
    ```
3.  **Follow Post-Setup Instructions from `setup.sh`:**
    The script will output next steps, including how to activate the virtual environment, create an admin user, and run the application.

4.  **Using the Makefile:**
    The `Makefile` provides convenient shortcuts for common tasks on Unix-like systems. Run `make` or `make help` to see all available targets. Key targets include:
    *   `make run-app`: Starts the Flask development server.
    *   `make test`: Runs unit tests.
    *   `make translations`: Manages language translation files.
    *   `make clean`: Cleans up generated files.
    *   Docker commands (see `make help`).

#### For Windows (using `setup.ps1` or `setup.bat`)

For Windows users, we provide a PowerShell script (`setup.ps1`) for comprehensive setup and a batch file (`setup.bat`) for convenience, especially for those more familiar with the Command Prompt (CMD).

1.  **Clone the Repository:** (If not already done)
    ```bash
    git clone <repository_url>
    cd <project_directory_name>
    ```

2.  **Option A: Using PowerShell (`setup.ps1` - Recommended for full setup process)**
    The `setup.ps1` script automates prerequisite checks, Python virtual environment creation, dependency installation, `.env` file configuration, and database initialization.
    *   **Execution Policy:** If you haven't run PowerShell scripts before, you might need to adjust the execution policy. Open PowerShell as Administrator and run:
        ```powershell
        Set-ExecutionPolicy RemoteSigned -Scope CurrentUser
        ```
        You can then close the Administrator PowerShell and open a regular PowerShell window in the project directory.
    *   **Run the script:**
        ```powershell
        .\setup.ps1
        ```
    *   Follow the on-screen prompts. The script will guide you through the configuration.

3.  **Option B: Using Command Prompt (`setup.bat` - Wrapper for common tasks)**
    The `setup.bat` script provides simple commands for common operations and can run the `setup.ps1` script for the initial setup.
    *   **To perform the initial environment setup:**
        Open Command Prompt (CMD) in the project directory and run:
        ```cmd
        setup.bat setup
        ```
        This will invoke `setup.ps1` (PowerShell) for the actual setup process. You might see PowerShell-specific prompts or need to confirm execution as mentioned above.
    *   **Other `setup.bat` commands** (after initial setup and venv activation):
        The batch file offers Makefile-like shortcuts:
        ```cmd
        setup.bat run-app   # Starts the Flask development server
        setup.bat test      # Runs tests
        setup.bat activate-venv-path # Shows how to activate venv
        setup.bat admin-help # Shows help for creating an admin user
        setup.bat help      # Shows all available commands
        ```

4.  **Follow Post-Setup Instructions from the scripts:**
    Both scripts will output next steps, including how to activate the virtual environment, create an admin user, and run the application.

    *   **Activating Virtual Environment in Windows:**
        *   In PowerShell: `.\venv\Scripts\Activate.ps1`
        *   In CMD: `venv\Scripts\activate.bat`

### 2. Environment Variables

Whether using Docker or non-Docker setup, you'll need a `.env` file.
*   If using `make setup` or `./setup.sh`, this file will be created and configured interactively.
*   If setting up manually or for Docker, copy `.env.example` to `.env`:
    ```bash
    cp .env.example .env
    ```
*   Open the `.env` file and **edit the variables as needed**. Key variables:
    *   `SECRET_KEY`: **Critical for security.** Generate a strong, random key (e.g., using `python -c 'import secrets; print(secrets.token_hex(24))'`). The `setup.sh` script does this automatically.
    *   `FLASK_APP`: Should be `wsgi:app`.
    *   `FLASK_ENV`: Set to `development` for development features.
    *   `DEBUG`: Set to `True` for development.
    *   **`DATABASE_URL`**:
        *   For **Docker setup**, this points to the PostgreSQL service: `DATABASE_URL=postgresql://course_user:course_password@db:5432/course_db` (ensure `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` in `.env` match these).
        *   For **Non-Docker setup using SQLite (default via `setup.sh`)**: The script will comment out this line, and the application will use `instance/pakmo_app.db`.
        *   For **Non-Docker setup using PostgreSQL**: Ensure this line points to your local PostgreSQL (e.g., `DATABASE_URL=postgresql://your_user:your_pass@localhost:5432/your_db`). The `setup.sh` script can configure this.
    *   **Redis related variables (`REDIS_URL`, `CELERY_BROKER_URL`, `CELERY_RESULT_BACKEND`) are no longer used by the core application due to Celery removal.** They can be removed from the `.env` file if Redis was only used for Celery. The Docker setup might still include a Redis service if it's used for other purposes (e.g., caching by other components, or if it's part of a broader stack).
    *   `APP_LOGO_PATH_FOR_REPORTS`: Optional path to a logo file for reports.

### 3. Option A: Docker-Based Setup (Recommended for Production-like Environment)

This setup provides the application, database (PostgreSQL), and Nginx. (Redis and Celery worker services have been removed from primary app functionality). The `Makefile` provides shortcuts.

*   **Build and Start Services:**
    ```bash
    make docker-build  # Only needed initially or if Dockerfile/requirements change
    make docker-up     # Starts services in detached mode
    # Or combined:
    make docker
    ```
*   **Accessing the Application:**
    *   Open your browser and go to: `http://localhost` (Nginx serves on port 80).
*   **Database Migrations:**
    *   Handled automatically by `entrypoint.sh` in the `app` container. View logs: `make docker-logs-app`.
*   **Creating an Initial Admin User:**
    *   Use `make docker-admin`. This will print the command template. Fill in your details and run it.
    *   **Example:**
        ```bash
        docker-compose exec app flask create-admin admin@example.com Admin User yoursecurepassword --department_name="Administration"
        ```
    *   **Seed Message Templates (after first startup and DB migration):**
        ```bash
        docker-compose exec app flask seed-templates
        # Or using make:
        make docker-seed-templates
        ```
        *(A `make docker-seed-templates` target would need to be added to the Makefile if it doesn't exist, e.g., `docker-compose exec app flask seed-templates`)*

*   **Viewing Logs:**
    *   `make docker-logs` (all services)
    *   `make docker-logs-app` (Flask app)
    *   (Celery worker logs are no longer applicable)
*   **Stopping Services:**
    *   `make docker-down` (stops and removes containers)
    *   `make docker-down-v` (stops and removes containers AND volumes - **deletes DB data**)
*   **Running Tests (Docker):**
    ```bash
    make docker-test
    ```
*   **Accessing Shell in App Container:**
    ```bash
    make docker-shell
    ```

### 4. Option B: Non-Docker Setup (Manual Fallback)

If you prefer not to use the setup scripts (`setup.sh` for Unix-like, `setup.ps1`/`setup.bat` for Windows), or if you encounter issues with them, you can follow these manual steps. The setup scripts essentially automate this process.

*   **Prerequisites:**
    *   Python 3.9+
    *   `pip` (Python package installer)
    *   `venv` (for creating virtual environments)
    *   Git

*   **Manual Setup Steps:**

    1.  **Clone Repository** (if not done).
        ```bash
        git clone <repository_url>
        cd <project_directory_name>
        ```

    2.  **Create and Activate Python Virtual Environment:**
        *   **Unix-like (bash/zsh):**
            ```bash
            python3 -m venv venv
            source venv/bin/activate
            ```
        *   **Windows (PowerShell):**
            ```powershell
            python -m venv venv
            .\venv\Scripts\Activate.ps1
            ```
        *   **Windows (CMD):**
            ```cmd
            python -m venv venv
            venv\Scripts\activate.bat
            ```

    3.  **Install Dependencies:**
        (Ensure your virtual environment is active)
        ```bash
        pip install -r requirements.txt
        ```

    4.  **Configure `.env` file:** (See "Environment Variables" section above for details on each variable).
        *   Copy `cp .env.example .env` (Unix) or `copy .env.example .env` (Windows).
        *   Generate a strong `SECRET_KEY`.
        *   Set `FLASK_APP=wsgi:app`, `FLASK_ENV=development`, `DEBUG=True`.
        *   Configure `DATABASE_URL`:
            *   For SQLite (default for manual non-Docker): Comment out the `DATABASE_URL` line. The app will create `instance/pakmo_app.db`.
            *   For PostgreSQL: Set it to your local PostgreSQL connection string (e.g., `postgresql://user:pass@localhost/dbname`).
        *   Remove or comment out `REDIS_URL`, `CELERY_BROKER_URL`, `CELERY_RESULT_BACKEND` as they are no longer used by the core application.

    5.  **Initialize Database & Apply Migrations:**
        (Ensure virtual environment is active)
        ```bash
        flask db upgrade
        ```
        *If this is a fresh setup and the `migrations` folder already exists from the repository, `flask db upgrade` should bring the database to the current schema. If starting from absolute scratch with no `migrations` folder (unlikely if you cloned the repo), you might theoretically need `flask db init` (once per project) and `flask db migrate` (after model changes) before `flask db upgrade`.*

    6.  **Create an Initial Admin User:**
        (Ensure virtual environment is active)
        ```bash
        flask create-admin <email> <first_name> <last_name> <password> --department_name="Administration"
        ```
        Example: `flask create-admin admin@example.com Admin User Str0ngPa55wOrd --department_name="Administration"`

    7.  **Running the Application:**
        (Ensure virtual environment is active)
        *   Flask App:
            ```bash
            flask run --host=0.0.0.0 --port=5000
            ```
        *   Access at `http://localhost:5000`.
        *   (Celery worker is no longer needed).

    8.  **Seed Initial Data (Optional but Recommended):**
        *   **Message Templates:** To populate default message templates used by various features (e.g., "Action Needed" dashboard):
            ```bash
            flask seed-templates
            ```
        *   This command needs to be run once after the database is set up.

### 5. Advanced Non-Docker: Using PostgreSQL (Manual or via setup scripts)

1.  Ensure PostgreSQL is installed and running. Create a database and user.
2.  If using `setup.sh`: When prompted for SQLite, choose 'n' and provide your PostgreSQL `DATABASE_URL`.
3.  If configuring `.env` manually: Set `DATABASE_URL` (e.g., `postgresql://user:pass@localhost/dbname`).
4.  Run `flask db upgrade` (done by `setup.sh` if used).

## Running Tests

*   **Using Docker:**
    ```bash
    make docker-test
    ```
*   **Non-Docker:**
    *   Ensure `venv` is active (e.g. `source venv/bin/activate`).
    *   It's recommended to use a separate test database. You can configure this by setting `FLASK_CONFIG=testing` in your `.env` file or as an environment variable. Ensure your `config.py` has a `TestingConfig` class that sets `SQLALCHEMY_DATABASE_URI` to a test database.
    ```bash
    make test
    ```

## Translations (Flask-Babel)

Use `make` targets for translation management (ensure `venv` is active, e.g. `source venv/bin/activate`):

1.  **Extract strings, update PO files, compile MO files:**
    ```bash
    make translations
    ```
    *This runs `make translations-extract`, then `make translations-update`.*
2.  **Manually translate** new/updated strings in each `pakmo/translations/<lang>/LC_MESSAGES/messages.po`.
3.  **Compile translations:**
    ```bash
    make translations-compile
    ```
    *(Individual targets `make translations-extract`, `make translations-update`, `make translations-compile` are also available.)*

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
*   **HTTPS:** Configure Nginx or your load balancer to handle HTTPS termination and secure communication.
*   **Logging:** Configure Gunicorn and Flask logging to output to appropriate locations or a centralized logging service in production.
*   **Synchronous Task Considerations:** Since CSV imports are now synchronous, be mindful of potential request timeouts if processing extremely large files. For very large data operations, an asynchronous approach (potentially re-introducing a simpler task queue or background job system if needed in the future) might be reconsidered.

## Backup and Restore

Pakmo includes CLI commands to backup and restore the application data, which includes the database and any uploaded files.

### Backup Storage Location

Backups are stored in the `instance/backups/` directory within your project. Each backup is a `.tar.gz` file named with a timestamp (e.g., `pakmo_backup_20231027120000.tar.gz`).

### Using the CLI Commands Directly

Ensure your virtual environment is activated (for non-Docker) or you are executing commands within the Docker `app` container.

*   **Create a Backup:**
    ```bash
    flask backup-restore backup
    ```
    This will create a new backup file in the `instance/backups/` directory.

*   **Restore from a Backup:**
    ```bash
    flask backup-restore restore <path_to_backup_file>
    ```
    Replace `<path_to_backup_file>` with the actual path to your backup file (e.g., `instance/backups/pakmo_backup_YYYYMMDDHHMMSS.tar.gz`).
    **Warning:** Restoring will overwrite existing database content and uploaded files. You will be prompted for confirmation.

### Using Makefile Targets

The `Makefile` provides convenient shortcuts:

*   **Non-Docker Environment:**
    *   Create a backup:
        ```bash
        make backup
        ```
    *   Restore from a backup:
        ```bash
        make restore
        ```
        You will be prompted to enter the path to the backup file.

*   **Docker Environment:**
    *   Create a backup:
        ```bash
        make docker-backup
        ```
        The backup will be created inside the Docker volume for the `instance` folder (e.g., at `/app/instance/backups/` inside the `app` container).
    *   Restore from a backup:
        ```bash
        make docker-restore
        ```
        You will be prompted to enter the *full path to the backup file as it exists inside the Docker `app` container*. For example: `/app/instance/backups/pakmo_backup_YYYYMMDDHHMMSS.tar.gz`.

### Important Considerations

*   **Disk Space:** Ensure you have sufficient disk space for storing backups.
*   **Restore Process:** The restore process will overwrite current data. It's recommended to stop the application or ensure no users are interacting with it during a restore operation to prevent data inconsistencies, although the CLI commands themselves don't enforce this.
*   **PostgreSQL Credentials:** The backup/restore scripts for PostgreSQL rely on the database connection URI defined in your `.env` file. Ensure these are correct and the necessary client tools (`pg_dump`, `psql`) are available in the environment where the commands are run (either locally or within the `app` Docker container).
*   **File Paths for Docker Restore:** When using `make docker-restore` or running `flask backup-restore restore` directly in the Docker container, the path to the backup file must be the path *inside the container's filesystem*.

### Admin Panel UI for Backup and Restore

Administrators can also manage backups and restores through the web interface:

1.  **Navigate to Admin Panel:** Log in as an admin user.
2.  **Access Backup & Restore:** On the main Admin Dashboard, find the "Backup & Restore" card and click "Manage Backups". This will take you to `/admin/backup-restore`.
3.  **Functionality:**
    *   **Create Backup:** Click the "Create New Backup" button. The system will generate a new backup. Upon completion, a message will be displayed, and the list of available backups will refresh.
    *   **List Available Backups:** The page displays a table of all backups found in the `instance/backups/` directory, showing filename, creation date, and size.
    *   **Create & Download Backup:** Click the "Create & Download Backup" button. The system will generate a new backup archive containing the current database and uploads, and your browser will prompt you to save this file to your local computer. This operation is synchronous and may take a few moments.
    *   **Restore from Backup:** Use the "Restore from Backup" section to upload a previously downloaded backup file (in `.tar.gz` format).
        *   Select the backup file from your computer.
        *   Click "Upload and Restore". You will be prompted for confirmation.
        *   If confirmed, the uploaded backup will be used to overwrite the current application data. This operation is synchronous.
    *   **Server-Side Backups:** This UI does not list or directly manage backups stored on the server (e.g., in `instance/backups/`). Server-side backups are created using the CLI commands (see below) and are subject to the Automated Backup Retention Policy if enabled.

**Note on UI Operations:** Both "Create & Download Backup" and "Restore from Backup" via the UI are **synchronous** operations. Your browser will wait for the process to complete. For very large datasets, these operations might take a significant amount of time.

### Automated Backup Retention Policy

The application can be configured to automatically delete old backups to save disk space. This feature uses APScheduler to run a daily cleanup task.

**Configuration (in `.env` file or directly in `config.py`):**

*   `BACKUP_RETENTION_POLICY_ENABLED`: Set to `True` to enable the policy. Defaults to `False`.
    *   Example: `BACKUP_RETENTION_POLICY_ENABLED=True`
*   `BACKUP_RETENTION_MAX_COUNT`: The maximum number of recent backups to keep. If set to `0`, this limit is not applied. Defaults to `0`.
    *   Example: `BACKUP_RETENTION_MAX_COUNT=7` (keeps the 7 newest backups)
*   `BACKUP_RETENTION_MAX_AGE_DAYS`: The maximum age (in days) for backups. Backups older than this will be deleted. If set to `0`, this limit is not applied. Defaults to `0`.
    *   Example: `BACKUP_RETENTION_MAX_AGE_DAYS=30` (deletes backups older than 30 days)

**How it Works:**
*   If enabled, a scheduled job runs daily (around 2 AM UTC by default).
*   The job checks for backups in the `instance/backups/` directory.
*   It applies the `BACKUP_RETENTION_MAX_COUNT` and `BACKUP_RETENTION_MAX_AGE_DAYS` policies. If both are set, a backup will be deleted if it violates *either* policy (i.e., it's too old OR it exceeds the count of newest backups to keep).
*   Actions are logged to the Flask application logs.

**Prerequisites for Retention Policy:**
*   `APScheduler` must be installed (`pip install APScheduler`). This is included in `requirements.txt`.

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
