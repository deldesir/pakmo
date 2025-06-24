import os
import logging
import glob # Keep for cleanup_old_backups_task
from datetime import datetime, timedelta # Keep for cleanup_old_backups_task
# subprocess and sys are no longer needed if execute_flask_command is removed.

# Logger for tasks run by APScheduler, especially for cleanup.
task_exec_logger = logging.getLogger(__name__ + '.task_executor')

# Removed execute_flask_command, run_backup_task, and run_restore_task
# as they are no longer used for UI-triggered actions.
# The UI now uses synchronous calls to utility functions.

def cleanup_old_backups_task():
    """
    Task function to clean up old backups based on retention policy.
    This is intended to be run by APScheduler for server-side backups.
    """
    task_exec_logger.info("APScheduler: cleanup_old_backups_task triggered.")
    from pakmo import create_app # Import app factory
    app = create_app() # Create an app instance for context
    with app.app_context():
        # Use app.logger now that we are in an app context
        enabled = current_app.config.get('BACKUP_RETENTION_POLICY_ENABLED', False)
        if not enabled:
            current_app.logger.info("APScheduler: Backup retention policy is disabled. Skipping cleanup.")
            return

        backup_folder = current_app.config.get('BACKUP_FOLDER')
        max_count = current_app.config.get('BACKUP_RETENTION_MAX_COUNT', 0)
        max_age_days = current_app.config.get('BACKUP_RETENTION_MAX_AGE_DAYS', 0)

        if not backup_folder or not os.path.exists(backup_folder):
            app.logger.error(f"APScheduler: Backup folder '{backup_folder}' not found or not configured. Skipping cleanup.")
            return

        if max_count == 0 and max_age_days == 0: # Ensure this condition is correctly logged
            app.logger.info("APScheduler: Backup retention policy enabled but no effective limits (max_count or max_age_days are zero). Skipping cleanup.")
            return

        app.logger.info(f"APScheduler: Starting backup cleanup. Policy: MaxCount={max_count}, MaxAgeDays={max_age_days}")

        backup_files = []
        # Ensure the pattern matches what perform_backup (via CLI) creates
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

        backup_files.sort(key=lambda x: x['mtime'], reverse=True) # Newest first

        files_to_delete = set()

        # Apply max_count policy (delete oldest if count exceeds max_count)
        if max_count > 0 and len(backup_files) > max_count:
            # Files are sorted newest first, so backup_files[max_count:] are the oldest ones to delete
            for bf_to_delete in backup_files[max_count:]:
                files_to_delete.add(bf_to_delete['path'])
            app.logger.info(f"APScheduler: Retention by count ({max_count}) marked {len(backup_files[max_count:])} file(s) for deletion.")

        # Apply max_age_days policy
        if max_age_days > 0:
            cutoff_time = datetime.now() - timedelta(days=max_age_days)
            cutoff_timestamp = cutoff_time.timestamp()
            aged_out_files_count = 0
            for bf in backup_files: # Iterate through all, even those potentially marked by count
                if bf['mtime'] < cutoff_timestamp:
                    if bf['path'] not in files_to_delete: # Count only newly added ones for this log message
                         aged_out_files_count +=1
                    files_to_delete.add(bf['path'])
            if aged_out_files_count > 0 :
                 app.logger.info(f"APScheduler: Retention by age ({max_age_days} days) additionally marked {aged_out_files_count} file(s) for deletion.")

        if not files_to_delete:
            app.logger.info("APScheduler: Backup cleanup task completed. No files met deletion criteria.")
            return

        app.logger.info(f"APScheduler: Total unique files to delete based on policy: {len(files_to_delete)}")
        deleted_count = 0
        for f_path_to_delete in files_to_delete:
            try:
                os.remove(f_path_to_delete)
                current_app.logger.info(f"APScheduler: Deleted old backup: {os.path.basename(f_path_to_delete)}")
                deleted_count += 1
            except Exception as e:
                current_app.logger.error(f"APScheduler: Error deleting backup file {f_path_to_delete}: {e}")

        app.logger.info(f"APScheduler: Backup cleanup task finished. Successfully deleted {deleted_count} out of {len(files_to_delete)} marked file(s).")
