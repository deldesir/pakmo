# Pakmo - Course Analytics Web Platform

## Brief Description
Pakmo is a Flask-based web application designed to track and analyze student progress in various courses. It aims to replace and enhance an existing Excel-based system by providing a more robust, scalable, and user-friendly platform for managing course data, enrollments, and activity completions.

## Getting Started / Setup Instructions

Follow these steps to set up and run the Pakmo application locally:

1.  **Clone the repository:**
    ```bash
    git clone <repository-url>
    cd <repository-directory>
    ```

2.  **Create and activate a virtual environment:**
    ```bash
    python -m venv venv
    ```
    -   On Linux/macOS:
        ```bash
        source venv/bin/activate
        ```
    -   On Windows:
        ```bash
        venv\Scripts\activate
        ```

3.  **Install dependencies:**
    *(Initially, a `requirements.txt` file will be provided. For now, install packages manually)*
    ```bash
    pip install Flask Flask-SQLAlchemy Flask-Migrate python-dotenv Werkzeug
    ```
    *(Note: `python-dotenv` is useful for managing environment variables, and `Werkzeug` is a dependency of Flask)*

4.  **Set the `FLASK_APP` environment variable:**
    -   On Linux/macOS:
        ```bash
        export FLASK_APP=wsgi.py
        ```
    -   On Windows:
        ```bash
        set FLASK_APP=wsgi.py
        ```
    *(This tells Flask where to find the application instance. Our `wsgi.py` creates the app using the factory pattern from the `pakmo` package.)*

5.  **Initialize/Upgrade the Database:**
    This command applies any pending database migrations. For the first time, it will create the database schema.
    ```bash
    flask db upgrade
    ```
    *(This will create a `pakmo.db` file in an `instance` folder in your project root if it doesn't exist, and set up all the tables.)*

6.  **Run the development server:**
    ```bash
    flask run
    ```
    The application should now be running on `http://127.0.0.1:5000/` (or another port if specified).

## Project Structure

-   `pakmo/`: This is the main application package.
    -   `__init__.py`: Contains the application factory (`create_app`) and initializes extensions.
    -   `models.py`: Defines the SQLAlchemy database models.
    -   *(Other blueprints, routes, services, etc., will be added here.)*
-   `migrations/`: Contains database migration scripts managed by Flask-Migrate.
-   `instance/`: Contains instance-specific files, like the SQLite database (`pakmo.db`) when running locally. This directory should typically be in `.gitignore`.
-   `config.py`: Stores configuration settings for the application (e.g., database URI, secret key).
-   `wsgi.py`: The entry point for WSGI servers, creates the Flask app instance.
-   `README.md`: This file.
-   `venv/`: (If created) The Python virtual environment directory.

---

This README provides a good starting point. It can be expanded later with more details on API endpoints, deployment, testing, etc.
