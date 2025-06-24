import subprocess
import os
import logging
import sys # To get current Python interpreter

task_exec_logger = logging.getLogger(__name__ + '.task_executor')

def execute_flask_command(command_args_without_flask_prefix):
    """Helper to run a flask command and log its output."""
    # Construct the command to use the same Python interpreter that's running APScheduler
    # This assumes APScheduler is running within the project's venv.
    python_executable = sys.executable # Path to current python interpreter
    # command = [python_executable, '-m', 'flask'] + command_args_without_flask_prefix
    # More robustly, find the flask script in venv's bin if sys.executable is not in venv/bin
    # For now, let's assume sys.executable is the venv python
    # And that `flask` is available as a module `-m flask`

    # Determine project root to set CWD correctly
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    # Construct path to the flask executable within the venv
    flask_script_path = os.path.join(os.path.dirname(python_executable), "flask")

    # Use the direct flask script path if it exists, otherwise try `python -m flask`
    # This is to be more robust if `flask` isn't directly on PATH for the subprocess env
    # but is in the venv's bin directory.

    # Revised command construction:
    # We need the flask script itself, not python -m flask, to ensure env vars like FLASK_APP are picked up by it.
    # The `flask` script in venv/bin usually sets up the environment correctly.
    command_to_run = [flask_script_path] + command_args_without_flask_prefix

    task_exec_logger.info(f"Attempting to execute: {' '.join(command_to_run)} in CWD: {project_root}")
    task_exec_logger.info(f"Using Python executable for context: {python_executable}")
    task_exec_logger.info(f"Using Flask script: {flask_script_path}")
    task_exec_logger.info(f"Subprocess environment will be a copy of os.environ.")

    try:
        process = subprocess.run(
            command_to_run,
            capture_output=True, text=True, check=False,
            env=os.environ.copy(),
            cwd=project_root
        )
        if process.returncode == 0:
            task_exec_logger.info(f"Flask command successful. Output: {process.stdout.strip()}")
            return True, process.stdout.strip()
        else:
            task_exec_logger.error(f"Flask command failed. RC: {process.returncode} Stderr: {process.stderr.strip()}, Stdout: {process.stdout.strip()}")
            return False, (process.stderr or process.stdout).strip()
    except FileNotFoundError as e:
        # This would happen if flask_script_path is wrong or not executable
        task_exec_logger.error(f"Flask script not found or not executable at '{flask_script_path}'. Error: {e}")
        task_exec_logger.error("Ensure your virtual environment is set up correctly and accessible.")
        return False, f"Flask script not found: {e}"
    except Exception as e:
        task_exec_logger.error(f"Exception executing Flask command: {e}", exc_info=True)
        return False, f"Exception: {e}"

def run_backup_task():
    task_exec_logger.info("APScheduler: run_backup_task triggered.")
    success, message = execute_flask_command(['backup-restore', 'backup'])
    if success:
        task_exec_logger.info("run_backup_task: Backup process reported success.")
    else:
        task_exec_logger.error(f"run_backup_task: Backup process reported failure: {message}")

def run_restore_task(backup_filepath):
    task_exec_logger.info(f"APScheduler: run_restore_task triggered for {backup_filepath}.")
    success, message = execute_flask_command(['backup-restore', 'restore', backup_filepath, '--yes'])
    if success:
        task_exec_logger.info(f"run_restore_task: Restore process for {backup_filepath} reported success.")
    else:
        task_exec_logger.error(f"run_restore_task: Restore process for {backup_filepath} reported failure: {message}")

# ... (cleanup_old_backups_task remains the same for now)
# Note: cleanup_old_backups_task needs to be imported in __init__.py if it's not already.
# Also, ensure its logging uses task_exec_logger or app.logger within app_context consistently.
import glob
from datetime import datetime, timedelta

def cleanup_old_backups_task():
    task_exec_logger.info("APScheduler: cleanup_old_backups_task triggered.")
    from pakmo import create_app
    app = create_app()
    with app.app_context():
        enabled = current_app.config.get('BACKUP_RETENTION_POLICY_ENABLED', False)
        if not enabled:
            current_app.logger.info("APScheduler: Backup retention policy is disabled. Skipping cleanup.")
            return

        backup_folder = current_app.config.get('BACKUP_FOLDER')
        max_count = current_app.config.get('BACKUP_RETENTION_MAX_COUNT', 0)
        max_age_days = current_app.config.get('BACKUP_RETENTION_MAX_AGE_DAYS', 0)

        if not backup_folder or not os.path.exists(backup_folder):
            app.logger.error(f"APScheduler: Backup folder '{backup_folder}' not found. Skipping cleanup.")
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
                    'mtime': stat.st_mtime
                })
            except Exception as e:
                current_app.logger.error(f"APScheduler: Error stating backup file {f_path}: {e}")

        backup_files.sort(key=lambda x: x['mtime'], reverse=True)
        files_to_delete = set()

        if max_count > 0 and len(backup_files) > max_count:
            files_to_delete.update(f['path'] for f in backup_files[max_count:])
            current_app.logger.info(f"APScheduler: Retention by count ({max_count}) marked {len(backup_files[max_count:])} older files for deletion.")

        if max_age_days > 0:
            cutoff_time = datetime.now() - timedelta(days=max_age_days)
            cutoff_timestamp = cutoff_time.timestamp()
            for bf in backup_files:
                if bf['mtime'] < cutoff_timestamp:
                    files_to_delete.add(bf['path'])
            app.logger.info(f"APScheduler: Retention by age ({max_age_days} days) marked files. Total unique to delete: {len(files_to_delete)}\")")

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
            app.logger.info("APScheduler: Backup cleanup task completed. No files needed deletion.")
