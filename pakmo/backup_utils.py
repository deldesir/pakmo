import os
import tarfile
import tempfile
import datetime
import subprocess
from urllib.parse import urlparse
from flask import current_app # For config access, though can be passed if preferred
from flask_babel import gettext as _ # For any messages, though direct UI messages are better

# Helper to get flask app config if needed, or pass config values directly
def _get_config_val(key, default=None):
    if current_app:
        return current_app.config.get(key, default)
    # Fallback if no app context, though these functions should ideally be called with context
    # or have config passed to them. For now, this relies on being called from CLI/routes.
    if key == 'SQLALCHEMY_DATABASE_URI':
        return os.environ.get('DATABASE_URL') # A common fallback
    if key == 'UPLOAD_FOLDER':
        return os.path.join(os.getcwd(), 'instance', 'uploads') # A very rough guess
    return default

def perform_backup(db_uri_str, upload_folder_path, output_dir_temp):
    """
    Performs the actual backup operations (database and uploads) and
    creates a compressed tar archive in the specified output_dir_temp.

    Args:
        db_uri_str (str): The SQLAlchemy database URI.
        upload_folder_path (str): Path to the folder containing uploads.
        output_dir_temp (str): The temporary directory where the final backup archive
                               and its components should be stored.

    Returns:
        str: The full path to the created backup archive file.

    Raises:
        Exception: If any part of the backup process fails.
    """
    db_backup_path_in_temp = None
    uploads_archive_path_in_temp = None

    # Ensure output_dir_temp exists (though tempfile.TemporaryDirectory usually handles this for its own dir)
    if not os.path.exists(output_dir_temp):
        os.makedirs(output_dir_temp, exist_ok=True)

    # --- Database Backup ---
    parsed_uri = urlparse(db_uri_str)
    db_type = parsed_uri.scheme
    # print(f"DEBUG: Backing up database (type: {db_type}) to temp dir: {output_dir_temp}") # Debugging

    if db_type.startswith('postgresql'):
        db_backup_filename = "db_dump.sql"
        db_backup_path_in_temp = os.path.join(output_dir_temp, db_backup_filename)

        pg_password = parsed_uri.password
        # Use the full URI for pg_dump if supported, simplifies command
        cmd = [
            'pg_dump',
            '--dbname=' + db_uri_str,
            '-f', db_backup_path_in_temp,
            '--no-owner',
            '--no-privileges'
        ]
        env = os.environ.copy()
        if pg_password:
            env['PGPASSWORD'] = pg_password

        process = subprocess.run(cmd, env=env, capture_output=True, text=True)
        if process.returncode != 0:
            error_msg = f"pg_dump failed: {process.stderr or process.stdout}"
            # print(f"DEBUG: {error_msg}") # Debugging
            raise Exception(error_msg)
        # print(f"DEBUG: PostgreSQL dump successful: {db_backup_path_in_temp}") # Debugging

    elif db_type == 'sqlite':
        # Path to SQLite file. If relative, it's usually relative to instance_path.
        # This logic needs to be robust if `current_app` is not available.
        # For now, assume db_uri_str for SQLite is an absolute path or resolvable.
        # If db_uri_str is like 'sqlite:///path/to/file.db', parsed_uri.path will be '/path/to/file.db'
        # If 'sqlite:////absolute/path/to/file.db', parsed_uri.path is also '/absolute/path/to/file.db'
        # If 'sqlite:///relative_to_instance.db', it's tricky without instance_path.
        # The CLI command usually runs with app context, so current_app.instance_path is available there.
        # For direct calls, the caller must ensure db_uri_str is absolute or correctly relative.

        # Let's assume parsed_uri.path gives us a usable path. For 'sqlite:///mydb.db', path is 'mydb.db'.
        # This requires careful handling by the caller if it's relative.
        # The URI from config.py for SQLite is 'sqlite:///' + absolute_path_to_db_file.
        # urlparse().path extracts this as /absolute_path_to_db_file (on Unix)
        # or C:/absolute_path_to_db_file (on Windows, if URI was sqlite:///C:/...).
        # This extracted path is what we should use directly.
        db_file_path_on_disk = parsed_uri.path

        # On Windows, if parsed_uri.path starts with '/' before a drive letter (e.g. /C:/path),
        # which can happen if the URI was like sqlite:////C:/path/to/db, strip the leading slash.
        if os.name == 'nt' and db_file_path_on_disk.startswith('/') and len(db_file_path_on_disk) > 2 and db_file_path_on_disk[2] == ':':
            db_file_path_on_disk = db_file_path_on_disk[1:]

        if not os.path.exists(db_file_path_on_disk):
            # This error means the URI itself is pointing to a non-existent file.
            # Attempt a fallback for truly relative URIs like 'sqlite:///mydb.db' if current_app is available
            # This should ideally not be the case if config.py is generating an absolute path in the URI.
            if current_app and not os.path.isabs(parsed_uri.path.lstrip('/')):
                path_component = parsed_uri.path
                if path_component.startswith('/'):
                    path_component = path_component.lstrip('/')
                resolved_with_instance = os.path.join(current_app.instance_path, path_component)

                if os.path.exists(resolved_with_instance):
                    db_file_path_on_disk = resolved_with_instance

            # Final check after potential fallback
            if not os.path.exists(db_file_path_on_disk):
                 raise Exception(f"SQLite database file not found. Path from URI: '{parsed_uri.path}'. Attempted resolution: '{db_file_path_on_disk}'. Ensure the path in URI is correct or absolute.")

        db_backup_filename = os.path.basename(db_file_path_on_disk)
        db_backup_path_in_temp = os.path.join(output_dir_temp, db_backup_filename)
        import shutil
        shutil.copy2(db_file_path_on_disk, db_backup_path_in_temp)
        # print(f"DEBUG: SQLite copied: {db_backup_path_in_temp}") # Debugging
    else:
        raise Exception(f"Unsupported database type for backup: {db_type}")

    # --- Archive Uploads ---
    if upload_folder_path and os.path.exists(upload_folder_path) and os.listdir(upload_folder_path):
        # print(f"DEBUG: Archiving uploads from: {upload_folder_path}") # Debugging
        uploads_archive_filename = "uploads.tar.gz"
        uploads_archive_path_in_temp = os.path.join(output_dir_temp, uploads_archive_filename)
        with tarfile.open(uploads_archive_path_in_temp, "w:gz") as tar:
            tar.add(upload_folder_path, arcname=os.path.basename(upload_folder_path) or 'uploads')
        # print(f"DEBUG: Uploads archived: {uploads_archive_path_in_temp}") # Debugging
    else:
        # print(f"DEBUG: Uploads folder '{upload_folder_path}' is empty or does not exist. Skipping.") # Debugging
        pass


    # --- Create Final Backup Archive ---
    timestamp = datetime.datetime.now().strftime("%Y%m%d%H%M%S")
    final_backup_filename = f"pakmo_backup_{timestamp}.tar.gz"
    # The final backup is also created *inside* output_dir_temp, as this whole dir might be temporary
    final_backup_filepath = os.path.join(output_dir_temp, final_backup_filename)
    # print(f"DEBUG: Creating final archive: {final_backup_filepath}") # Debugging

    with tarfile.open(final_backup_filepath, "w:gz") as tar:
        if db_backup_path_in_temp and os.path.exists(db_backup_path_in_temp):
            tar.add(db_backup_path_in_temp, arcname=os.path.basename(db_backup_path_in_temp))
        if uploads_archive_path_in_temp and os.path.exists(uploads_archive_path_in_temp):
            tar.add(uploads_archive_path_in_temp, arcname=os.path.basename(uploads_archive_path_in_temp))

    # print(f"DEBUG: Final backup created: {final_backup_filepath}") # Debugging
    return final_backup_filepath

def perform_restore(backup_filepath_param, db_uri_str, upload_folder_path):
    """
    Performs the actual restore operations (database and uploads) from a backup archive.

    Args:
        backup_filepath_param (str): Path to the backup archive file.
        db_uri_str (str): The SQLAlchemy database URI.
        upload_folder_path (str): Path to the folder where uploads should be restored.

    Raises:
        Exception: If any part of the restore process fails.
    """
    # print(f"DEBUG: Starting perform_restore for {backup_filepath_param}") # Debugging
    with tempfile.TemporaryDirectory() as temp_extract_dir:
        # --- Extract the main backup archive ---
        # print(f"DEBUG: Extracting {backup_filepath_param} to {temp_extract_dir}") # Debugging
        with tarfile.open(backup_filepath_param, "r:gz") as tar:
            tar.extractall(path=temp_extract_dir)

        # --- Identify extracted components ---
        # (This logic assumes simple basenames as stored by perform_backup)
        db_dump_filename_expected_sql = "db_dump.sql" # For PostgreSQL
        # For SQLite, the filename is the original db filename. We need to discover it.
        # Or, assume it's the only .db file, or has a known pattern if perform_backup standardizes it.
        # Let's search for .sql or .db files.

        extracted_db_dump_path = None
        extracted_uploads_archive_path = None

        for item_name in os.listdir(temp_extract_dir):
            if item_name.endswith('.sql'): # PostgreSQL dump
                extracted_db_dump_path = os.path.join(temp_extract_dir, item_name)
                # print(f"DEBUG: Found SQL dump: {extracted_db_dump_path}") # Debugging
                break # Assume only one .sql file
            elif item_name.endswith('.db'): # SQLite dump
                extracted_db_dump_path = os.path.join(temp_extract_dir, item_name)
                # print(f"DEBUG: Found SQLite DB: {extracted_db_dump_path}") # Debugging
                break # Assume only one .db file

        uploads_archive_in_backup_name = "uploads.tar.gz"
        potential_uploads_path = os.path.join(temp_extract_dir, uploads_archive_in_backup_name)
        if os.path.exists(potential_uploads_path):
            extracted_uploads_archive_path = potential_uploads_path
            # print(f"DEBUG: Found uploads archive: {extracted_uploads_archive_path}") # Debugging


        if not extracted_db_dump_path:
            raise Exception("Database dump (.sql or .db) not found in the backup archive.")

        # --- Restore Database ---
        parsed_uri = urlparse(db_uri_str)
        db_type = parsed_uri.scheme
        # print(f"DEBUG: Restoring database (type: {db_type})") # Debugging

        if db_type.startswith('postgresql'):
            pg_password = parsed_uri.password
            # Ensure pg_dump included 'DROP TABLE IF EXISTS' or handle cleanup if needed.
            # psql will execute the .sql file.
            cmd = ['psql', '--dbname=' + db_uri_str, '-f', extracted_db_dump_path]
            env = os.environ.copy()
            if pg_password:
                env['PGPASSWORD'] = pg_password

            process = subprocess.run(cmd, env=env, capture_output=True, text=True)
            if process.returncode != 0:
                error_msg = f"psql restore failed: {process.stderr or process.stdout}"
                # print(f"DEBUG: {error_msg}") # Debugging
                raise Exception(error_msg)
            # print(f"DEBUG: PostgreSQL restore successful.") # Debugging

        elif db_type == 'sqlite':
            db_file_path_from_uri = parsed_uri.path
            db_file_path_on_disk = db_file_path_from_uri
            if os.name == 'nt' and db_file_path_from_uri.startswith('/') and len(db_file_path_from_uri) > 2 and db_file_path_from_uri[2] == ':':
                db_file_path_on_disk = db_file_path_from_uri[1:]

            if not os.path.exists(db_file_path_on_disk):
                if current_app and not os.path.isabs(parsed_uri.path.lstrip('/')):
                    path_component = parsed_uri.path
                    if path_component.startswith('/'):
                        path_component = path_component.lstrip('/')
                    resolved_with_instance = os.path.join(current_app.instance_path, path_component)
                    if os.path.exists(resolved_with_instance):
                        db_file_path_on_disk = resolved_with_instance

                if not os.path.exists(db_file_path_on_disk):
                    raise Exception(f"SQLite database file (target for restore) not found. Path from URI: '{db_file_path_from_uri}'. Attempted resolution: '{db_file_path_on_disk}'. Cannot determine where to restore the SQLite DB.")

            # Ensure directory for SQLite file exists
            db_dir = os.path.dirname(db_file_path_on_disk)
            if not os.path.exists(db_dir):
                os.makedirs(db_dir, exist_ok=True)

            import shutil
            shutil.copy2(extracted_db_dump_path, db_file_path_on_disk)
            # print(f"DEBUG: SQLite DB restored to: {db_file_path_on_disk}") # Debugging
        else:
            raise Exception(f"Unsupported database type for restore: {db_type}")

        # --- Restore Uploads ---
        if extracted_uploads_archive_path:
            if not upload_folder_path:
                # print("DEBUG: Upload folder path not configured. Skipping uploads restore.") # Debugging
                pass # Or raise warning/error based on strictness
            else:
                # print(f"DEBUG: Restoring uploads to: {upload_folder_path}") # Debugging
                if os.path.exists(upload_folder_path):
                    # print(f"DEBUG: Removing existing uploads from {upload_folder_path}") # Debugging
                    import shutil
                    for item in os.listdir(upload_folder_path):
                        item_path_on_disk = os.path.join(upload_folder_path, item)
                        if os.path.isdir(item_path_on_disk):
                            shutil.rmtree(item_path_on_disk)
                        else:
                            os.remove(item_path_on_disk)
                else:
                    # print(f"DEBUG: Upload folder {upload_folder_path} does not exist, creating.") # Debugging
                    os.makedirs(upload_folder_path, exist_ok=True)

                with tarfile.open(extracted_uploads_archive_path, "r:gz") as tar:
                    # The archive contains a single directory (e.g., "uploads").
                    # Extract its contents into the target upload_folder_path.
                    temp_upload_extract_subdir = os.path.join(temp_extract_dir, "temp_uploads_extracted_content")
                    os.makedirs(temp_upload_extract_subdir, exist_ok=True)
                    tar.extractall(path=temp_upload_extract_subdir)

                    # Content is likely in temp_upload_extract_subdir/uploads/*
                    # Find the actual source directory of extracted content
                    extracted_content_source_dir = temp_upload_extract_subdir
                    items_in_temp_subdir = os.listdir(temp_upload_extract_subdir)
                    if len(items_in_temp_subdir) == 1 and \
                       os.path.isdir(os.path.join(temp_upload_extract_subdir, items_in_temp_subdir[0])):
                        extracted_content_source_dir = os.path.join(temp_upload_extract_subdir, items_in_temp_subdir[0])

                    for item in os.listdir(extracted_content_source_dir):
                        s_item = os.path.join(extracted_content_source_dir, item)
                        d_item = os.path.join(upload_folder_path, item)
                        if os.path.isdir(s_item):
                            shutil.copytree(s_item, d_item, dirs_exist_ok=True)
                        else:
                            shutil.copy2(s_item, d_item)
                # print(f"DEBUG: Uploads restored to {upload_folder_path}") # Debugging
        else:
            # print("DEBUG: No uploads archive found in backup. Skipping uploads restore.") # Debugging
            pass
    # print(f"DEBUG: perform_restore for {backup_filepath_param} completed.") # Debugging
    return True # Indicate success
