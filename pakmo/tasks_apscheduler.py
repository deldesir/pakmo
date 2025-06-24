import subprocess
import os
# We will get the app from the factory

def run_backup_task():
    """
    Task function to be executed by APScheduler for creating a backup.
    """
    from pakmo import create_app # Import your app factory
    app = create_app()
    with app.app_context(): # Setup application context
        app.logger.info("APScheduler: Starting backup task.")
        try:
            process = subprocess.run(
                ['flask', 'backup-restore', 'backup'],
                capture_output=True, text=True, check=False,
                env=os.environ.copy()
            )
            if process.returncode == 0:
                app.logger.info(f"APScheduler: Backup task completed successfully. Output: {process.stdout.strip()}")
            else:
                app.logger.error(f"APScheduler: Backup task failed. Error: {(process.stderr or process.stdout).strip()}")
        except Exception as e:
            app.logger.error(f"APScheduler: Exception in backup task: {e}", exc_info=True)

def run_restore_task(backup_filepath):
    """
    Task function for restoring a backup.
    """
    from pakmo import create_app
    app = create_app()
    with app.app_context():
        app.logger.info(f"APScheduler: Starting restore task for {backup_filepath}.")
        try:
            cmd = ['flask', 'backup-restore', 'restore', backup_filepath, '--yes']
            process = subprocess.run(
                cmd,
                capture_output=True, text=True, check=False,
                env=os.environ.copy()
            )
            if process.returncode == 0:
                app.logger.info(f"APScheduler: Restore task for {backup_filepath} completed successfully. Output: {process.stdout.strip()}")
            else:
                app.logger.error(f"APScheduler: Restore task for {backup_filepath} failed. Error: {(process.stderr or process.stdout).strip()}")
        except Exception as e:
            app.logger.error(f"APScheduler: Exception in restore task for {backup_filepath}: {e}", exc_info=True)

# The cleanup_old_backups_task already uses this pattern correctly.
import glob
from datetime import datetime, timedelta
# Ensure current_app is not used directly at module level or without context in cleanup_old_backups_task
# It was already correctly structured to use `with app.app_context():`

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
