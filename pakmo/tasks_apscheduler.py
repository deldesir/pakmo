import subprocess
import os
import logging # Use standard logging for initial check if app.logger fails

# Get a basic logger for task execution issues before app context is available
task_exec_logger = logging.getLogger(__name__ + '.task_executor')

def execute_flask_command(command_args):
    """Helper to run a flask command and log its output."""
    try:
        task_exec_logger.info(f"Executing Flask command: {' '.join(command_args)}")
        process = subprocess.run(
            command_args,
            capture_output=True, text=True, check=False,
            env=os.environ.copy(), # Important: ensure flask can be found in PATH
            cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))) # Run from project root
        )
        if process.returncode == 0:
            task_exec_logger.info(f"Flask command successful. Output: {process.stdout.strip()}")
            return True, process.stdout.strip()
        else:
            task_exec_logger.error(f"Flask command failed. Stderr: {process.stderr.strip()}, Stdout: {process.stdout.strip()}")
            return False, (process.stderr or process.stdout).strip()
    except FileNotFoundError as e:
        task_exec_logger.error(f"Flask command not found. Ensure Flask is in PATH for the scheduler's environment. Error: {e}")
        return False, f"Flask command not found: {e}"
    except Exception as e:
        task_exec_logger.error(f"Exception executing Flask command: {e}", exc_info=True)
        return False, f"Exception: {e}"

def run_backup_task():
    task_exec_logger.info("APScheduler: run_backup_task triggered.")
    # The issue might be that 'flask' isn't found or the working directory is wrong
    # when subprocess is called from APScheduler's thread.
    # Explicitly provide the path to flask if needed, or ensure PATH is correct.
    # For simplicity, assuming 'flask' is in PATH. Setting CWD to project root.
    success, message = execute_flask_command(['flask', 'backup-restore', 'backup'])
    if success:
        task_exec_logger.info("run_backup_task: Backup process reported success.")
    else:
        task_exec_logger.error(f"run_backup_task: Backup process reported failure: {message}")

def run_restore_task(backup_filepath):
    task_exec_logger.info(f"APScheduler: run_restore_task triggered for {backup_filepath}.")
    success, message = execute_flask_command(['flask', 'backup-restore', 'restore', backup_filepath, '--yes'])
    if success:
        task_exec_logger.info(f"run_restore_task: Restore process for {backup_filepath} reported success.")
    else:
        task_exec_logger.error(f"run_restore_task: Restore process for {backup_filepath} reported failure: {message}")

# cleanup_old_backups_task needs similar review if it uses app.logger directly
# For now, focusing on backup/restore tasks.
# The cleanup_old_backups_task uses create_app() and app.app_context(),
# which is generally correct but could be failing if create_app() has issues when called from APScheduler.
# Let's simplify logging there too for a moment for consistency if this works.

import glob
from datetime import datetime, timedelta
# Ensure current_app is not used directly at module level or without context in cleanup_old_backups_task
# It was already correctly structured to use `with app.app_context():`

def cleanup_old_backups_task():
    task_exec_logger.info("APScheduler: cleanup_old_backups_task triggered.")
    from pakmo import create_app
    app = create_app()
    with app.app_context():
        # ... (rest of the logic is likely fine if app context is established)
        # For now, I'll keep the existing logic inside cleanup_old_backups_task
        # as it was more robustly trying to use app.logger.
        # The primary suspect for failure was the subprocess environment for backup/restore.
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
        # ... (rest of the function as it was)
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
