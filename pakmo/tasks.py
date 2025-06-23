# This file will contain synchronous utility functions for CSV processing.
# It was formerly Celery tasks.

import csv
import os
from datetime import datetime # For parsing dates
from flask import current_app
from werkzeug.security import generate_password_hash
from pakmo import db # db is correctly imported from pakmo package
# Removed: from .celery_app import celery
from .models import User, Department, Course, CourseActivity, Enrollment, ActivityCompletion

VALID_ROLES = ['Student', 'Admin', 'Teacher', 'Faculty']

# Removed @celery.task decorator and 'self' parameter
def process_user_import_csv(file_path): # Renaming to process_user_update_csv might be better, but keeping for now to minimize route changes first
    """
    Processes a CSV file to UPDATE existing users, primarily their phone numbers.
    Required CSV Columns: Email
    Optional CSV Columns: Phone Number, Professional Phone Number
    It will NOT create users. It will NOT update Name, Department, or Role from this CSV.
    """
    processed_count = 0
    # created_count = 0 # Users will not be created
    updated_count = 0
    skipped_count = 0
    error_details = []

    try:
        with open(file_path, mode='r', encoding='utf-8-sig') as csvfile: # utf-8-sig handles BOM
            reader = csv.DictReader(csvfile) # Use DictReader for easier column access

            # Normalize header names (case-insensitive, strip spaces)
            reader.fieldnames = [name.strip().lower().replace(' ', '_') for name in reader.fieldnames]
            actual_headers = set(reader.fieldnames)

            # Define required and optional headers for this specific update functionality
            # 'email' is essential for matching. 'name' could be an alternative for matching if specified.
            # For now, strictly 'email' for matching.
            required_headers_for_update = {'email'}
            optional_update_headers = {'phone_number', 'professional_phone_number'}
            # 'name' could be in the CSV for user reference but won't be used for updating User.name here.

            if not required_headers_for_update.issubset(actual_headers):
                missing_required = list(required_headers_for_update - actual_headers)
                error_message = f"CSV file for user update is missing required headers: {missing_required}. Found headers: {list(actual_headers)}"
                error_details.append(error_message)
                current_app.logger.error(f"User update from CSV failed: {error_message}")
                if os.path.exists(file_path):
                    os.remove(file_path)
                return {"status": "Failed", "message": f"Missing required CSV headers for update: {missing_required}.", "details": error_details}

            for row_num, row in enumerate(reader, start=2):
                email = row.get('email', '').strip().lower()
                if not email:
                    error_details.append(f"Row {row_num}: Missing 'email' for matching. Skipping row.")
                    skipped_count += 1
                    continue

                user = User.query.filter_by(email=email).first()

                if not user:
                    error_details.append(f"Row {row_num}: User with email '{email}' not found. Skipping update as this function does not create users.")
                    skipped_count += 1
                    continue

                # User found, proceed to update phone numbers if provided
                updated_this_user = False
                if 'phone_number' in actual_headers:
                    phone_number = row.get('phone_number', '').strip() or None
                    if user.phone_number != phone_number:
                        user.phone_number = phone_number
                        updated_this_user = True

                if 'professional_phone_number' in actual_headers:
                    professional_phone_number = row.get('professional_phone_number', '').strip() or None
                    if user.professional_phone_number != professional_phone_number:
                        user.professional_phone_number = professional_phone_number
                        updated_this_user = True

                if updated_this_user:
                    updated_count += 1
                    current_app.logger.info(f"User update from CSV: Updated phone numbers for user {email}")
                else:
                    # Log if no actual change was made to phone numbers for this user
                    current_app.logger.info(f"User update from CSV: No phone number changes for user {email} from CSV row.")
                    # Not strictly a skipped row in terms of errors, but no update occurred.
                    # We could add another counter for "no changes needed". For now, it's just processed.

                processed_count += 1
                if processed_count % 50 == 0: # Commit every 50 records
                    db.session.commit()
                    current_app.logger.info(f"User import: Committed batch of 50 records. Total processed: {processed_count}")

            db.session.commit() # Final commit for any remaining records

    except FileNotFoundError:
        current_app.logger.error(f"User import failed: File not found at {file_path}")
        error_details.append(f"File not found at {file_path}")
        # No need to os.remove if not found
        return {"status": "Failed", "message": "Import file not found.", "details": error_details}
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"User import failed: An error occurred during CSV processing: {e}", exc_info=True)
        error_details.append(f"An unexpected error occurred: {str(e)}")
        # Clean up the file if it exists and an error occurred during processing
        if os.path.exists(file_path):
            os.remove(file_path)
        return {"status": "Failed", "message": "Error during CSV processing.", "details": error_details, "errors": len(error_details)}
    finally:
        if os.path.exists(file_path): # Ensure cleanup even if processing stops early
            os.remove(file_path)
            current_app.logger.info(f"User import: Deleted temporary file {file_path}")

    summary_message = (
        f"User update from CSV completed. " # Changed text
        f"Processed: {processed_count}, Updated: {updated_count}, Skipped (user not found or no changes): {skipped_count}." # Adjusted counters
    )
    current_app.logger.info(summary_message)
    if error_details:
        current_app.logger.warning(f"User update from CSV encountered issues: {error_details}")

    return {"status": "Completed", "message": summary_message, "updated": updated_count, "skipped": skipped_count, "errors": error_details} # Removed "created"


# Removed @celery.task decorator and 'self' parameter
def process_course_progress_csv(course_id, file_path):
    """
    Processes a CSV file to import course progress.
    Deletes all existing progress for the course, then reloads from CSV.
    """
    processed_rows = 0
    skipped_user_rows = 0
    activity_completions_created = 0
    dynamic_activities_created = 0
    error_details = []

    try:
        course = Course.query.get(course_id)
        if not course:
            current_app.logger.error(f"Course progress import: Course with ID {course_id} not found. Aborting.")
            if os.path.exists(file_path): os.remove(file_path)
            return {"status": "Failed", "message": f"Course with ID {course_id} not found."}

        current_app.logger.info(f"Starting course progress import for course: {course.name} (ID: {course_id}). File: {file_path}")

        # Delete existing progress for this course
        existing_enrollments = Enrollment.query.filter_by(course_id=course.id).all()
        if existing_enrollments:
            enrollment_ids = [e.id for e in existing_enrollments]
            # Delete ActivityCompletions associated with these enrollments
            ActivityCompletion.query.filter(ActivityCompletion.enrollment_id.in_(enrollment_ids)).delete(synchronize_session=False)
            # It might be desirable to delete the Enrollments themselves if the CSV is the sole source of truth
            # For now, just deleting completions to allow users not in CSV to retain enrollment status.
            # If enrollments were to be deleted: Enrollment.query.filter(Enrollment.id.in_(enrollment_ids)).delete(synchronize_session=False)
            db.session.commit()
            current_app.logger.info(f"Deleted existing ActivityCompletions for {len(existing_enrollments)} enrollments in course {course.name}.")
        else:
            current_app.logger.info(f"No existing enrollments found for course {course.name} to delete progress from.")

        # Process CSV
        with open(file_path, mode='r', encoding='utf-8-sig') as csvfile:
            reader = csv.DictReader(csvfile)
            headers = reader.fieldnames

            # Identify student identifier column (e.g., 'Email address', 'email', 'ID')
            # Making it more flexible:
            student_id_col_options = ['email address', 'email', 'user_email', 'student_email', 'id', 'user_id', 'student_id']
            student_id_col = None
            for option in student_id_col_options:
                if option in headers:
                    student_id_col = option
                    break
                elif option.lower() in [h.lower() for h in headers]: # case insensitive check
                    student_id_col = next(h for h in headers if h.lower() == option.lower())
                    break

            if not student_id_col:
                msg = "Could not find a student identifier column (e.g., 'Email address', 'ID') in CSV."
                current_app.logger.error(f"Course progress import: {msg}")
                if os.path.exists(file_path): os.remove(file_path)
                return {"status": "Failed", "message": msg}

            # Identify activity columns (those not ending in " - Completion date" and not the ID cols)
            # Let's assume initial columns like "First name", "Last name", "Department", "Email address" are not activities.
            # A more robust way might be to define a starting point for activity columns or a pattern.
            # For now, a simple heuristic:
            non_activity_prefixes = ['first name', 'last name', 'department', 'email', 'id', 'user', 'student', 'name'] # Added 'name'
            activity_columns = []
            activity_name_to_header_map = {} # To map clean activity name to original header

            for header in headers:
                if header == student_id_col or header.lower().endswith(" - completion date"):
                    continue
                is_non_activity = False
                for prefix in non_activity_prefixes:
                    if header.lower().startswith(prefix):
                        is_non_activity = True
                        break
                if not is_non_activity:
                    activity_columns.append(header)
                    activity_name_to_header_map[header.strip()] = header # Store original header

            if not activity_columns:
                msg = "No activity columns identified in the CSV."
                current_app.logger.warning(f"Course progress import: {msg}")
                # Don't fail, just means no progress to import, but deletions happened.
                # if os.path.exists(file_path): os.remove(file_path) # Keep file for inspection
                # return {"status": "Warning", "message": msg}


            for row_num, row in enumerate(reader, start=2):
                processed_rows += 1
                student_identifier = row.get(student_id_col, '').strip()
                if not student_identifier:
                    error_details.append(f"Row {row_num}: Missing student identifier in column '{student_id_col}'. Skipping.")
                    skipped_user_rows += 1
                    continue

                user = User.query.filter(User.email == student_identifier.lower()).first() # Assuming email is identifier

                if not user:
                    # Attempt to create the user if not found
                    full_name_csv = row.get('Name', '').strip() # Assuming 'Name' column for full name
                    if not full_name_csv:
                        error_details.append(f"Row {row_num}: User with identifier '{student_identifier}' not found and 'Name' column is missing for creation. Skipping.")
                        skipped_user_rows += 1
                        continue

                    parts = full_name_csv.split(' ', 1)
                    first_name = parts[0]
                    last_name = parts[1] if len(parts) > 1 else None

                    department_name_csv = row.get('Department', '').strip()
                    department = None
                    if department_name_csv:
                        department = Department.query.filter_by(name=department_name_csv).first()
                        if not department:
                            department = Department(name=department_name_csv)
                            db.session.add(department)
                            # We might want to flush here to get department.id if needed immediately,
                            # but for assigning to user, commit at the end of row processing is fine.
                            current_app.logger.info(f"Course progress import: Created new department '{department_name_csv}' for user '{student_identifier}'.")
                            # db.session.flush() # Optional: if department.id is needed before commit

                    user = User(
                        email=student_identifier.lower(),
                        first_name=first_name,
                        last_name=last_name,
                        password_hash="STUDENT_DATA_ONLY_NO_LOGIN", # Placeholder for non-loginable students
                        role="Student", # Default role
                        department=department # Assign department object
                    )
                    db.session.add(user)
                    current_app.logger.info(f"Course progress import: Created new user '{student_identifier}' with name '{full_name_csv}'.")
                    # Need to flush to get user.id for enrollment
                    try:
                        db.session.flush()
                    except Exception as e_flush:
                        db.session.rollback()
                        error_details.append(f"Row {row_num}: Failed to flush new user {student_identifier} to DB. Error: {str(e_flush)}. Skipping.")
                        current_app.logger.error(f"Course progress import: DB flush error for new user {student_identifier}: {e_flush}")
                        skipped_user_rows += 1
                        continue

                # Ensure user object has an ID, crucial if it was just created and flushed
                if not user.id:
                    # This case should ideally be caught by the flush error handling above.
                    # If user creation failed silently or flush didn't populate ID for some reason.
                    error_details.append(f"Row {row_num}: User object for '{student_identifier}' has no ID after creation attempt. Skipping enrollment.")
                    current_app.logger.error(f"Course progress import: User '{student_identifier}' has no ID. Skipping.")
                    skipped_user_rows += 1
                    continue


                enrollment = Enrollment.query.filter_by(student_id=user.id, course_id=course.id).first()
                if not enrollment:
                    enrollment = Enrollment(student_id=user.id, course_id=course.id, enrollment_date=datetime.utcnow().date())
                    db.session.add(enrollment)
                    db.session.flush() # Get enrollment.id for ActivityCompletion

                for activity_header_original in activity_columns:
                    activity_name_clean = activity_header_original.strip() # Use the cleaned name for DB lookup/creation
                    activity_status = row.get(activity_header_original, '').strip()

                    # If activity status is empty, "Not completed", "0", etc., skip it.
                    # This needs to be defined based on expected CSV values. Assuming "Completed" or non-empty for now.
                    if not activity_status or activity_status.lower() in ["not completed", "incomplete", "0", "no", "false"]:
                        continue

                    completion_date_str = row.get(f"{activity_header_original} - Completion date", '').strip()
                    parsed_date = None
                    if completion_date_str:
                        try:
                            # Try common date formats
                            parsed_date = datetime.strptime(completion_date_str.split()[0], '%Y-%m-%d').date() # Handles "YYYY-MM-DD HH:MM:SS" or "YYYY-MM-DD"
                        except ValueError:
                            try:
                                parsed_date = datetime.strptime(completion_date_str.split()[0], '%m/%d/%Y').date() # Handles "MM/DD/YYYY HH:MM:SS" or "MM/DD/YYYY"
                            except ValueError:
                                error_details.append(f"Row {row_num}, User {user.email}, Activity '{activity_name_clean}': Invalid date format '{completion_date_str}'. Skipping completion.")
                                continue # Skip this activity completion if date is invalid
                    else: # If status indicates completion but no date, use today or skip. For now, skip.
                        error_details.append(f"Row {row_num}, User {user.email}, Activity '{activity_name_clean}': Marked complete but no completion date provided. Skipping completion.")
                        continue

                    if not parsed_date: # Should be caught by above, but as a safeguard
                        continue

                    course_activity = CourseActivity.query.filter_by(course_id=course.id, name=activity_name_clean).first()
                    if not course_activity:
                        # Determine order_index based on column order in CSV
                        try:
                            # Find index of the original header (case-sensitive match from activity_columns)
                            order_index = headers.index(activity_header_original)
                        except ValueError:
                            # Fallback if header somehow not in original headers list (should not happen)
                            order_index = len(activity_columns) # Append at the end
                            error_details.append(f"Warning: Could not determine exact order for new activity '{activity_name_clean}'. Appending.")

                        course_activity = CourseActivity(course_id=course.id, name=activity_name_clean, order_index=order_index)
                        db.session.add(course_activity)
                        db.session.flush() # Get ID for ActivityCompletion
                        dynamic_activities_created +=1
                        current_app.logger.info(f"Dynamically created CourseActivity: '{activity_name_clean}' for course {course.name}")

                    # Check if completion already exists (shouldn't due to delete step, but good for robustness if delete step changes)
                    existing_completion = ActivityCompletion.query.filter_by(
                        enrollment_id=enrollment.id,
                        activity_id=course_activity.id
                    ).first()

                    if not existing_completion:
                        completion = ActivityCompletion(
                            enrollment_id=enrollment.id,
                            activity_id=course_activity.id,
                            completion_date=parsed_date
                        )
                        db.session.add(completion)
                        activity_completions_created += 1
                    # else: (Handle updates to completion_date? For now, assume reload means fresh state)
                    #    existing_completion.completion_date = parsed_date

            db.session.commit()

    except FileNotFoundError:
        current_app.logger.error(f"Course progress import: File not found at {file_path}")
        return {"status": "Failed", "message": f"Import file not found: {file_path}"}
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Course progress import: Error during CSV processing for course ID {course_id}. Error: {e}", exc_info=True)
        error_details.append(f"An unexpected error occurred: {str(e)}")
        return {"status": "Failed", "message": f"Error during CSV processing: {str(e)}", "details": error_details}
    finally:
        if os.path.exists(file_path):
            os.remove(file_path)
            current_app.logger.info(f"Course progress import: Deleted temporary file {file_path}")

    summary_message = (
        f"Course progress import for '{course.name if course else 'Unknown Course'}' completed. "
        f"Rows processed: {processed_rows}, Users skipped: {skipped_user_rows}, "
        f"Activity completions created: {activity_completions_created}, "
        f"Dynamic activities created: {dynamic_activities_created}."
    )
    current_app.logger.info(summary_message)
    if error_details:
        current_app.logger.warning(f"Course progress import encountered issues: {error_details}")

    return {"status": "Completed", "message": summary_message, "completions_created": activity_completions_created, "activities_created": dynamic_activities_created, "skipped_users": skipped_user_rows, "errors": error_details}
