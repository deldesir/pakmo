from .celery_app import celery # Import the celery instance from pakmo.celery_app

@celery.task(name='pakmo.tasks.example_task') # Naming the task is good practice
def example_task(x, y):
    """
    A simple example task that adds two numbers.
    """
    result = x + y
    # You could add logging here, e.g., current_app.logger.info(f"Task example_task: {x} + {y} = {result}")
    # Note: direct use of current_app.logger might require the task to be bound (bind=True)
    # or for logging to be configured to work outside app context if not using ContextTask properly.
    # However, with ContextTask, app context should be available.
    return result

@celery.task(name='pakmo.tasks.another_example')
def another_example():
    """
    Another example task, perhaps for periodic execution or specific non-parameterized actions.
    """
    # Example: print to worker log
    print("Another example task executed.")
    return "Done"

# To call these tasks from your Flask app:
# from .tasks import example_task
# task_instance = example_task.delay(5, 10)
# print(f"Task ID: {task_instance.id}")
# result = task_instance.get(timeout=10) # Waits for result, with timeout
# print(f"Task Result: {result}")
#
# another_example.delay()

# Remember, the Celery worker needs to be running for tasks to be processed.
# Worker command (assuming celery instance is 'celery' in pakmo/__init__.py):
# celery -A pakmo.celery worker -l info

import csv
import os
from datetime import datetime # For parsing dates
from flask import current_app
from werkzeug.security import generate_password_hash
from pakmo import db # db is correctly imported from pakmo package
from .celery_app import celery # celery is imported from .celery_app module
from .models import User, Department, Course, CourseActivity, Enrollment, ActivityCompletion

VALID_ROLES = ['Student', 'Admin', 'Teacher', 'Faculty']

@celery.task(name='pakmo.tasks.process_user_import_csv', bind=True)
def process_user_import_csv(self, file_path):
    """
    Processes a CSV file to import or update users.
    CSV Columns: Name, Email, Phone Number (optional), Professional Phone Number (optional), Department Name, Role
    """
    processed_count = 0
    created_count = 0
    updated_count = 0
    skipped_count = 0
    error_details = []

    try:
        with open(file_path, mode='r', encoding='utf-8-sig') as csvfile: # utf-8-sig handles BOM
            reader = csv.DictReader(csvfile) # Use DictReader for easier column access

            # Normalize header names (case-insensitive, strip spaces)
            reader.fieldnames = [name.strip().lower().replace(' ', '_') for name in reader.fieldnames]

            actual_headers = set(reader.fieldnames)
            required_headers = {'name', 'email', 'department_name', 'role'}

            if not required_headers.issubset(actual_headers):
                missing_required = list(required_headers - actual_headers)
                error_message = f"CSV file is missing required headers: {missing_required}. Found headers: {list(actual_headers)}"
                error_details.append(error_message)
                current_app.logger.error(f"User import failed: {error_message}")
                if os.path.exists(file_path): # Ensure file exists before trying to remove
                    os.remove(file_path)
                return {"status": "Failed", "message": f"Missing required CSV headers: {missing_required}.", "details": error_details}

            for row_num, row in enumerate(reader, start=2): # start=2 for 1-based header + 1-based data row
                # Name processing
                full_name_csv = row.get('name', '').strip()
                csv_first_name = None
                csv_last_name = None

                if not full_name_csv:
                    error_details.append(f"Row {row_num}: Missing or empty 'Name' field in CSV. Skipping user.")
                    skipped_count += 1
                    continue # Skip this row as first_name is mandatory in User model

                parts = full_name_csv.split(' ', 1) # Split only on the first space
                if len(parts) > 1:
                    csv_first_name = parts[0]
                    csv_last_name = parts[1]
                else:
                    csv_first_name = parts[0]
                    # csv_last_name remains None, which is fine as it's nullable

                email = row.get('email', '').strip().lower()
                phone_number = row.get('phone_number', '').strip() or None
                professional_phone_number = row.get('professional_phone_number', '').strip() or None
                department_name = row.get('department_name', '').strip()
                role = row.get('role', '').strip().capitalize() # Capitalize to match common role format

                # Validate required fields (email, department_name, role are already checked by header validation)
                # csv_first_name is already handled above.
                if not email or not department_name or not role: # Name (full_name_csv) was checked, csv_first_name derived
                    error_details.append(f"Row {row_num}: Missing Email, Department Name, or Role. Skipping user {email or 'unknown'}.")
                    skipped_count += 1
                    continue

                if role not in VALID_ROLES:
                    error_details.append(f"Row {row_num}: Invalid role '{role}'. Must be one of {VALID_ROLES}. Skipping user {email}.")
                    skipped_count += 1
                    continue

                department = Department.query.filter_by(name=department_name).first()
                if not department:
                    error_details.append(f"Row {row_num}: Department '{department_name}' not found. Skipping user {email}.")
                    skipped_count += 1
                    continue

                user = User.query.filter_by(email=email).first()
                if user: # Existing user
                    user.first_name = csv_first_name
                    user.last_name = csv_last_name
                    user.phone_number = phone_number
                    user.professional_phone_number = professional_phone_number
                    user.department_id = department.id
                    user.role = role
                    # Password is not updated from CSV for existing users for security.
                    updated_count += 1
                    current_app.logger.info(f"User import: Updated user {email}")
                else: # New user
                    user = User(
                        first_name=csv_first_name,
                        last_name=csv_last_name,
                        email=email,
                        password_hash="NO_LOGIN_FOR_STUDENT_DATA", # Set non-loginable password for new CSV users
                        department_id=department.id,
                        role=role,
                        phone_number=phone_number,
                        professional_phone_number=professional_phone_number
                    )
                    db.session.add(user)
                    created_count += 1
                    current_app.logger.info(f"User import: Created new user {email}")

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
        f"User import task completed. "
        f"Processed: {processed_count}, Created: {created_count}, Updated: {updated_count}, Skipped: {skipped_count}."
    )
    current_app.logger.info(summary_message)
    if error_details:
        current_app.logger.warning(f"User import encountered issues: {error_details}")

    return {"status": "Completed", "message": summary_message, "created": created_count, "updated": updated_count, "skipped": skipped_count, "errors": error_details}


@celery.task(name='pakmo.tasks.process_course_progress_csv', bind=True)
def process_course_progress_csv(self, course_id, file_path):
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
            non_activity_prefixes = ['first name', 'last name', 'department', 'email', 'id', 'user', 'student']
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
