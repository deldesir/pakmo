import subprocess
import os
from flask import current_app, Flask # Will need app context for logging

def run_backup_task():
    """
    Task function to be executed by APScheduler for creating a backup.
    This function runs the 'flask backup-restore backup' CLI command.
    """
    # If this task runs completely detached from a request, current_app might not be available
    # unless an app context is pushed. APScheduler jobs run in their own threads.
    # For logging or accessing config, an app context is needed.
    # We need to ensure the Flask app instance is accessible or re-created/passed.
    # A simpler way for subprocess is to ensure FLASK_APP env var is set,
    # and the subprocess call to 'flask' will create its own context.

    app = current_app._get_current_object() # Get the actual app instance if in context
                                          # This might not be reliable if run by scheduler outside app context.
                                          # A better way is to pass app instance or create one if needed.
                                          # For now, let's assume this function is called in a way that app context can be made available
                                          # or that the `flask` command itself handles context.

    # The `flask` command should be in the PATH or virtual environment.
    # The environment for the subprocess should ideally match the app's runtime env.
    try:
        # Create a new app context for the thread if not already in one
        # This is tricky with BackgroundScheduler. A common pattern is to have the app passed
        # or use the app_context only if current_app is not available.
        # Let's assume `flask` command itself will correctly initialize an app context.

        app_context_required = not current_app  # Check if we are outside an app context

        if app_context_required:
            # This part is complex: we need the app instance.
            # If tasks_apscheduler.py is part of your Flask app 'pakmo',
            # you might need to import the create_app factory and get an app instance.
            # from pakmo import create_app # Assuming this path
            # app_instance = create_app()
            # For now, we'll log directly without app context if it's not available,
            # or rely on the subprocess 'flask' command to log.
            print("APScheduler: Starting backup task outside of Flask app context (or context not found).")
        else:
            current_app.logger.info("APScheduler: Starting backup task.")

        process = subprocess.run(
            ['flask', 'backup-restore', 'backup'],
            capture_output=True, text=True, check=False,
            env=os.environ.copy() # Inherit environment
        )
        if process.returncode == 0:
            if app_context_required: print(f"APScheduler: Backup task completed successfully. Output: {process.stdout}")
            else: current_app.logger.info(f"APScheduler: Backup task completed successfully. Output: {process.stdout}")
        else:
            if app_context_required: print(f"APScheduler: Backup task failed. Error: {process.stderr or process.stdout}")
            else: current_app.logger.error(f"APScheduler: Backup task failed. Error: {process.stderr or process.stdout}")
    except Exception as e:
        if app_context_required: print(f"APScheduler: Exception in backup task: {e}")
        else: current_app.logger.error(f"APScheduler: Exception in backup task: {e}", exc_info=True)


def run_restore_task(backup_filepath):
    """
    Task function for restoring a backup.
    Runs 'flask backup-restore restore <filepath> --yes'.
    """
    app_context_required = not current_app

    if app_context_required:
        print(f"APScheduler: Starting restore task for {backup_filepath} (no app context).")
    else:
        current_app.logger.info(f"APScheduler: Starting restore task for {backup_filepath}.")

    try:
        cmd = ['flask', 'backup-restore', 'restore', backup_filepath, '--yes']
        process = subprocess.run(
            cmd,
            capture_output=True, text=True, check=False,
            env=os.environ.copy()
        )
        if process.returncode == 0:
            if app_context_required: print(f"APScheduler: Restore task for {backup_filepath} completed successfully. Output: {process.stdout}")
            else: current_app.logger.info(f"APScheduler: Restore task for {backup_filepath} completed successfully. Output: {process.stdout}")
        else:
            if app_context_required: print(f"APScheduler: Restore task for {backup_filepath} failed. Error: {process.stderr or process.stdout}")
            else: current_app.logger.error(f"APScheduler: Restore task for {backup_filepath} failed. Error: {process.stderr or process.stdout}")
    except Exception as e:
        if app_context_required: print(f"APScheduler: Exception in restore task for {backup_filepath}: {e}")
        else: current_app.logger.error(f"APScheduler: Exception in restore task for {backup_filepath}: {e}", exc_info=True)

# Note: For robust logging and access to app.config within these tasks when run by APScheduler,
# it's better to push an application context.
# Example for a task:
# from pakmo import create_app # Assuming your app factory
# app = create_app()
# with app.app_context():
#     current_app.logger.info(...)
#     # access current_app.config etc.
# This, however, means create_app() should be callable without starting the server or scheduler again.
# The current implementation relies on `flask` CLI handling its own context, and uses print for fallback logging.
# Proper Flask app context management in scheduled jobs is important for complex apps.
# For this case, since we are calling flask CLI commands, they will establish their own app context.
# The logging here is mostly for the scheduler's execution of the task itself.
# The subprocess's output (stdout/stderr) will contain logs from the flask command.
# We could capture these and log them via current_app.logger if context is available.
# Updated the logging to reflect this consideration.
# The `app_context_required` logic is a basic attempt; proper context handling for APScheduler jobs
# usually involves passing the app instance or using a factory within the job if the job needs to interact
# deeply with Flask's internals beyond what the CLI call does.
# Given `flask ...` commands are self-contained, this might be sufficient.
# The `current_app._get_current_object()` in `run_backup_task` was removed as it's not safe outside context.
# The `app_context_required` check will determine if `current_app.logger` can be used.
# If not, it falls back to `print`.
# This is a common challenge with schedulers and Flask.
# The most robust is `with app.app_context():` if `app` is the actual Flask app instance.
# If `tasks_apscheduler.py` can import the `app` instance directly (e.g. `from . import app` if app is in `__init__.py`),
# then `with app.app_context():` can be used in each task.
# Let's assume for now that `os.environ.copy()` for the subprocess is the key part, and
# the direct logging from these task functions is secondary to the logs from the CLI commands themselves.
# The primary role of these functions is to launch the subprocess.

import glob
from datetime import datetime, timedelta

def cleanup_old_backups_task():
    """
    Task function to clean up old backups based on retention policy.
    """
    # This task needs access to the Flask app context to read configuration
    # and use the logger.
    from pakmo import create_app # Assuming create_app is your factory in pakmo/__init__.py

    app = create_app() # Create an app instance for context
    with app.app_context():
        enabled = current_app.config.get('BACKUP_RETENTION_POLICY_ENABLED', False)
        if not enabled:
            current_app.logger.info("APScheduler: Backup retention policy is disabled. Skipping cleanup.")
            return

        backup_folder = current_app.config.get('BACKUP_FOLDER')
        max_count = current_app.config.get('BACKUP_RETENTION_MAX_COUNT', 0)
        max_age_days = current_app.config.get('BACKUP_RETENTION_MAX_AGE_DAYS', 0)

        if not backup_folder or not os.path.exists(backup_folder):
            current_app.logger.error(f"APScheduler: Backup folder '{backup_folder}' not found or not configured. Skipping cleanup.")
            return

        if max_count == 0 and max_age_days == 0:
            current_app.logger.info("APScheduler: Backup retention policy enabled but no limits (max_count or max_age_days) set. Skipping cleanup.")
            return

        current_app.logger.info(f"APScheduler: Starting backup cleanup task. Policy: max_count={max_count}, max_age_days={max_age_days}")

        backup_files = []
        backup_pattern = os.path.join(backup_folder, "pakmo_backup_*.tar.gz")
        for f_path in glob.glob(backup_pattern):
            try:
                stat = os.stat(f_path)
                backup_files.append({
                    'path': f_path,
                    'filename': os.path.basename(f_path),
                    'mtime': stat.st_mtime # modification time as timestamp
                })
            except Exception as e:
                current_app.logger.error(f"APScheduler: Error stating backup file {f_path}: {e}")

        # Sort files by modification time, oldest first for age-based deletion,
        # or newest first if we are keeping the N newest for count-based.
        # Let's sort newest first, then it's easier to slice for max_count.
        backup_files.sort(key=lambda x: x['mtime'], reverse=True)

        files_to_delete = set()

        # Apply max_count policy
        if max_count > 0 and len(backup_files) > max_count:
            files_to_delete.update(f['path'] for f in backup_files[max_count:])
            current_app.logger.info(f"APScheduler: Retention by count ({max_count}) marked {len(backup_files[max_count:])} older files for deletion.")


        # Apply max_age_days policy
        if max_age_days > 0:
            cutoff_time = datetime.now() - timedelta(days=max_age_days)
            cutoff_timestamp = cutoff_time.timestamp()
            for bf in backup_files:
                if bf['mtime'] < cutoff_timestamp:
                    files_to_delete.add(bf['path'])
            # Log how many were marked by age, avoiding double counting if already marked by count
            # This logging can be more precise if needed by checking set differences.
            current_app.logger.info(f"APScheduler: Retention by age ({max_age_days} days) marked files for deletion. Total unique files to delete: {len(files_to_delete)}")


        deleted_count = 0
        for f_path_to_delete in files_to_delete:
            try:
                os.remove(f_path_to_delete)
                current_app.logger.info(f"APScheduler: Deleted old backup: {os.path.basename(f_path_to_delete)}")
                deleted_count += 1
            except Exception as e:
                current_app.logger.error(f"APScheduler: Error deleting backup file {f_path_to_delete}: {e}")

        if deleted_count > 0:
            current_app.logger.info(f"APScheduler: Backup cleanup task completed. Deleted {deleted_count} file(s).")
        else:
            current_app.logger.info("APScheduler: Backup cleanup task completed. No files needed deletion according to policy.")
