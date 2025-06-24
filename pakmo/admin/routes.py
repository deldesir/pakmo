from flask import render_template, redirect, url_for, flash, request, jsonify # Added jsonify
from flask_login import login_required, current_user
import os # For path operations
from werkzeug.utils import secure_filename # For securing filenames
from flask import current_app # To access app.config
from ..auth.decorators import admin_required
from ..models import User, Course, CourseActivity, Enrollment, ActivityCompletion, ContactLog # Import all needed models
from .. import db # Import db for database operations
from . import bp
from flask_babel import _
from ..forms import AddCourseForm, EditCourseForm, CourseProgressImportForm, EditUserForm, EditContactLogForm, MessageTemplateForm, SiteSettingsForm
from ..tasks import process_course_progress_csv
from ..models import Department, MessageTemplate, SiteSetting # Required for populating department choices
from sqlalchemy import func # For database functions like COUNT
from datetime import datetime, timedelta # For date calculations
from werkzeug.security import generate_password_hash # For hashing new user passwords
import subprocess # For calling CLI commands
import glob # For listing backup files
import humanize # For human-readable file sizes

# Example: Admin dashboard or a simple admin home page
@bp.route('/')
@login_required
@admin_required
def index():
    total_users = User.query.count()
    total_courses = Course.query.count()

    # Recent System Events: Count ContactLog entries from the last 7 days
    seven_days_ago = datetime.utcnow() - timedelta(days=7)
    recent_events_count = ContactLog.query.filter(ContactLog.contact_date >= seven_days_ago).count()

    return render_template('admin_dashboard.html',
                           title=_('Admin Dashboard'),
                           total_users=total_users,
                           total_courses=total_courses,
                           recent_events_count=recent_events_count,
                           current_app=current_app)

@bp.route('/users')
@login_required
@admin_required
def list_users():
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 25, type=int) # Default to 25 items per page
    # Ensure per_page is within a reasonable range if needed, e.g., max 100
    if per_page > 100:
        per_page = 100

    # Example ordering: by user ID. Could be by email, name, etc.
    # Consistent ordering is important for pagination.
    users_pagination = User.query.order_by(User.id.asc()).paginate(page=page, per_page=per_page, error_out=False)
    # error_out=False means if page is out of range, it shows an empty list instead of 404

    users = users_pagination.items
    return render_template('users.html',
                           title=_('Manage Users'),
                           users=users,
                           pagination=users_pagination, # Pass pagination object to template
                           current_app=current_app)

@bp.route('/courses')
@login_required
@admin_required
def list_courses():
    courses = Course.query.all()
    return render_template('courses.html', title=_('Manage Courses'), courses=courses, current_app=current_app)

@bp.route('/add_course', methods=['GET', 'POST'])
@login_required
@admin_required
def add_course():
    form = AddCourseForm()
    if form.validate_on_submit():
        new_course = Course(name=form.name.data, category=form.category.data)
        db.session.add(new_course)
        db.session.commit()
        flash(_('Course "%(course_name)s" has been added successfully.', course_name=new_course.name), 'success')
        return redirect(url_for('admin.list_courses'))
    return render_template('course_form.html', title=_('Add New Course'), form=form, form_action=url_for('admin.add_course'), current_app=current_app)

@bp.route('/edit_course/<int:course_id>', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_course(course_id):
    course = Course.query.get_or_404(course_id)
    form = EditCourseForm(obj=course) # Pre-populate form with course data
    if form.validate_on_submit():
        course.name = form.name.data
        course.category = form.category.data
        db.session.commit()
        flash(_('Course "%(course_name)s" has been updated successfully.', course_name=course.name), 'success')
        return redirect(url_for('admin.list_courses'))
    return render_template('course_form.html', title=_('Edit Course'), form=form, form_action=url_for('admin.edit_course', course_id=course_id), current_app=current_app)

# Removed the /update_users route and update_users() function

@bp.route('/import_course_progress', methods=['GET', 'POST'])
@login_required
@admin_required
def import_course_progress():
    form = CourseProgressImportForm()
    form.course_id.choices = [(c.id, c.name) for c in Course.query.order_by('name').all()]

    if form.validate_on_submit():
        course_id = form.course_id.data
        file = form.csv_file.data
        filename = secure_filename(file.filename)

        upload_folder = current_app.config.get('UPLOAD_FOLDER', 'instance/uploads')
        if not os.path.exists(upload_folder):
            os.makedirs(upload_folder, exist_ok=True)

        file_path = os.path.join(upload_folder, filename)
        file.save(file_path)

        # Call the function directly instead of using Celery
        result = process_course_progress_csv(course_id, file_path) # Direct call

        # Provide feedback based on the result
        if result.get("status") == "Completed":
            flash(_('Course progress import completed: %(message)s', message=result.get("message")), 'success')
        elif result.get("status") == "Failed":
            flash(_('Course progress import failed: %(message)s Details: %(details)s', message=result.get("message"), details=str(result.get("details"))), 'danger')
        else:
            flash(_('Course progress import finished with an unknown status.'), 'warning')

        return redirect(url_for('admin.index'))

    return render_template('import_course_progress.html', title=_('Import Course Progress'), form=form, current_app=current_app)

@bp.route('/edit_user/<int:user_id>', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_user(user_id):
    is_new_user = (user_id == 0)
    form_action_title = "" # Initialize form_action_title

    if is_new_user:
        user = User()
        form_action_title = _('Add New User')
        # For a new user, original_email is None.
        # The EditUserForm is initialized with is_new_user=True which handles password validators.
        form = EditUserForm(original_email=None, is_new_user=True)
    else:
        user = User.query.get_or_404(user_id)
        form_action_title = _('Edit User')
        # For an existing user, pass their current email and set is_new_user=False.
        # obj=user pre-populates the form with existing data.
        form = EditUserForm(original_email=user.email, obj=user, is_new_user=False)

    # Populate department choices
    form.department_id.choices = [(0, _('No Department'))] + [(d.id, d.name) for d in Department.query.order_by('name').all()]

    if form.validate_on_submit():
        user.first_name = form.first_name.data.strip()
        user.last_name = form.last_name.data.strip() if form.last_name.data else None
        user.email = form.email.data.strip().lower()
        user.phone_number = form.phone_number.data.strip() if form.phone_number.data else None
        user.professional_phone_number = form.professional_phone_number.data.strip() if form.professional_phone_number.data else None
        user.role = form.role.data.strip()

        if form.department_id.data and form.department_id.data > 0:
            user.department_id = form.department_id.data
        else:
            user.department_id = None

        # Handle password for new user or if password is being changed for existing user
        if form.password.data: # This implies password was entered
            if is_new_user or (not is_new_user and form.password.data): # Always set for new, or if provided for existing
                user.password_hash = generate_password_hash(form.password.data)
        elif is_new_user:
            # This case should ideally be caught by form validation (password required for new user)
            # but as a safeguard:
            flash(_('Password is required for a new user.'), 'danger')
            return render_template('admin/edit_user.html',
                                   title=form_action_title,
                                   form=form,
                                   user=user, # Pass user, even if new and empty, for template consistency
                                   is_new_user=is_new_user,
                                   current_app=current_app)

        try:
            if is_new_user:
                db.session.add(user)
                flash_message = _('User "%(user_email)s" has been added successfully.', user_email=user.email)
            else:
                flash_message = _('User "%(user_email)s" has been updated successfully.', user_email=user.email)

            db.session.commit()
            flash(flash_message, 'success')
            return redirect(url_for('admin.list_users'))
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"Error processing user {user.email if user.email else 'new user'}: {e}")
            flash(_('Error processing user: %(error)s', error=str(e)), 'danger')

    # Pre-select department for GET request if user has no department
    if request.method == 'GET':
        if not is_new_user and user.department_id is None:
            form.department_id.data = 0 # Default to 'No Department'
        elif is_new_user:
            form.department_id.data = 0 # Default for new user form

    return render_template('admin/edit_user.html',
                           title=form_action_title,
                           form=form,
                           user=user, # Pass user, even if new and empty, for template consistency
                           is_new_user=is_new_user,
                           current_app=current_app)

@bp.route('/inline_edit_user', methods=['POST'])
@login_required
@admin_required
def inline_edit_user():
    data = request.get_json()
    if not data:
        return jsonify({'status': 'error', 'message': _('Invalid request. No JSON data received.')}), 400

    user_id = data.get('user_id')
    field_name = data.get('field_name')
    new_value = data.get('new_value', '').strip() # Default to empty string and strip

    if not all([user_id, field_name]):
        return jsonify({'status': 'error', 'message': _('Missing user_id or field_name.')}), 400

    user = User.query.get(user_id)
    if not user:
        return jsonify({'status': 'error', 'message': _('User not found.')}), 404

    allowed_fields = ['first_name', 'last_name', 'role', 'phone_number', 'professional_phone_number']
    if field_name not in allowed_fields:
        return jsonify({'status': 'error', 'message': _('Field %(field_name)s is not allowed for inline editing.') % {'field_name': field_name}}), 400

    # Basic validation for required fields
    if field_name in ['first_name', 'role'] and not new_value:
        # For dynamic field names in messages, it's better to have specific messages if possible,
        # or a generic one like _("Field cannot be empty.") if field names aren't predefined for translation.
        # Here, since 'first_name' and 'role' are known, we can be specific.
        if field_name == 'first_name':
            return jsonify({'status': 'error', 'message': _('First name cannot be empty.')}), 400
        elif field_name == 'role':
            return jsonify({'status': 'error', 'message': _('Role cannot be empty.')}), 400
        # Fallback for any other unexpected case, though logic implies only these two
        return jsonify({'status': 'error', 'message': _('%(field_name)s cannot be empty.') % {'field_name': field_name.replace("_", " ").capitalize()}}), 400


    # For nullable fields, allow empty string to set them to None
    if field_name in ['last_name', 'phone_number', 'professional_phone_number'] and not new_value:
        new_value = None

    try:
        setattr(user, field_name, new_value)
        db.session.commit()
        # Return the processed new value (e.g. None if it was an empty string for a nullable field)
        # For display consistency, it might be better to return the actual attribute value after commit
        processed_value = getattr(user, field_name)
        return jsonify({'status': 'success', 'message': _('User updated successfully.'), 'newValue': processed_value if processed_value is not None else ''})
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error during inline edit for user {user_id}, field {field_name}: {e}")
        return jsonify({'status': 'error', 'message': _('An error occurred: %(error_message)s') % {'error_message': str(e)}}), 500

@bp.route('/users/<int:user_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_user(user_id):
    user_to_delete = User.query.get_or_404(user_id)

    if user_to_delete.id == current_user.id:
        flash(_('You cannot delete your own account.'), 'danger')
        return redirect(url_for('admin.list_users'))

    try:
        # Note: This is a simple delete. If User model has relationships that are
        # non-nullable and don't have cascade delete, this operation might fail
        # due to database integrity constraints.
        # Example related data: Enrollments, ContactLogs (as student or as contacter).
        # A more robust implementation would handle these explicitly based on policy
        # (e.g., delete related records, nullify foreign keys if nullable, or prevent deletion).

        # For now, we rely on current DB schema's relationship handling (e.g. ondelete SET NULL or CASCADE if defined)
        # or expect potential integrity errors if not handled.

        db.session.delete(user_to_delete)
        db.session.commit()
        flash(_('User "%(email)s" has been deleted successfully.', email=user_to_delete.email), 'success')
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error deleting user {user_to_delete.email}: {e}")
        flash(_('Error deleting user "%(email)s": %(error)s. Check for related data (enrollments, contact logs) that might prevent deletion.',
                email=user_to_delete.email, error=str(e)), 'danger')

    return redirect(url_for('admin.list_users'))

@bp.route('/site_settings', methods=['GET', 'POST'])
@login_required
@admin_required
def site_settings():
    form = SiteSettingsForm()

    # Populate choices for template selection fields
    available_templates = [('', _('--- None (Use Convention/Fallback) ---'))] + \
                          [(tpl.name, tpl.name) for tpl in MessageTemplate.query.order_by('name').all()]

    form_fields_to_populate_choices = [
        'action_needed_whatsapp_default_template_name',
        'student_dashboard_whatsapp_default_template_name',
        'template_name_for_gap_gt_14',
        'template_name_for_gap_gt_7',
        'template_name_for_progress_lt_20_percent',
        'template_name_for_status_not_started',
        'template_name_for_status_inactive'
    ]
    for field_name in form_fields_to_populate_choices:
        if hasattr(form, field_name):
            getattr(form, field_name).choices = available_templates

    if form.validate_on_submit():
        settings_to_update = {
            'action_needed_whatsapp_default_template_name': form.action_needed_whatsapp_default_template_name.data,
            'student_dashboard_whatsapp_default_template_name': form.student_dashboard_whatsapp_default_template_name.data,
            'template_name_for_gap_gt_14': form.template_name_for_gap_gt_14.data,
            'template_name_for_gap_gt_7': form.template_name_for_gap_gt_7.data,
            'template_name_for_progress_lt_20_percent': form.template_name_for_progress_lt_20_percent.data,
            'template_name_for_status_not_started': form.template_name_for_status_not_started.data,
            'template_name_for_status_inactive': form.template_name_for_status_inactive.data
        }
        try:
            for key, value in settings_to_update.items():
                setting = SiteSetting.query.filter_by(key=key).first()
                if not setting: # If setting doesn't exist, create it
                    setting = SiteSetting(key=key)
                    db.session.add(setting)
                # Store empty string from form as None in DB if it means 'no selection'
                # Or store as empty string if that's preferred. For SelectField, empty value is often default.
                setting.value = value if value else None
            db.session.commit()
            flash(_('Site settings updated successfully.'), 'success')
            return redirect(url_for('admin.site_settings'))
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"Error updating site settings: {e}")
            flash(_('Error updating site settings: %(error)s', error=str(e)), 'danger')

    # Populate form with current settings for GET request
    elif request.method == 'GET':
        # Iterate over form fields that correspond to SiteSetting keys by matching form field names
        for field_name in form_fields_to_populate_choices: # Re-use the list from choices population
            if not hasattr(form, field_name): # Should not happen if form is consistent
                continue

            # The key in SiteSetting model is the same as the form field's name
            setting = SiteSetting.query.filter_by(key=field_name).first()
            if setting and setting.value:
                form[field_name].data = setting.value # Corrected: field_name instead of key_name
            else:
                form[field_name].data = '' # Corrected: field_name instead of key_name. Default to the 'None' option (empty value)

    return render_template('admin/site_settings.html',
                           title=_('Site Settings'),
                           form=form,
                           current_app=current_app)

@bp.route('/student/<int:student_id>/contact_logs')
@login_required
@admin_required
def student_contact_logs(student_id):
    student = User.query.get_or_404(student_id)
    # Ensure the user is a student, or adjust logic if admins can have contact logs recorded against them
    if 'Student' not in student.role:
        flash(_('Contact logs are typically for students.'), 'warning')
        # Or abort(404) if strictly students only

    # Fetch contact logs, ordered by date descending
    logs = ContactLog.query.filter_by(student_id=student.id).order_by(ContactLog.contact_date.desc()).all()

    return render_template('admin/student_contact_logs.html',
                           title=_('Contact Logs for %(student_name)s', student_name=student.first_name + " " + (student.last_name or "")),
                           student=student,
                           logs=logs,
                           current_app=current_app)

@bp.route('/contact_log/<int:log_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_contact_log(log_id):
    log_entry = ContactLog.query.get_or_404(log_id)
    student = User.query.get_or_404(log_entry.student_id) # To link back or display student info
    form = EditContactLogForm(obj=log_entry) # Pre-populate form with log data

    if form.validate_on_submit():
        log_entry.method = form.method.data.strip() if form.method.data else None
        log_entry.reason = form.reason.data.strip() if form.reason.data else None
        log_entry.notes = form.notes.data.strip() if form.notes.data else None
        # contact_date and contacted_by_id are not changed here by design for now.

        try:
            db.session.commit()
            flash(_('Contact log entry updated successfully.'), 'success')
            return redirect(url_for('admin.student_contact_logs', student_id=log_entry.student_id))
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"Error updating contact log {log_entry.id}: {e}")
            flash(_('Error updating contact log: %(error)s', error=str(e)), 'danger')

    return render_template('admin/edit_contact_log.html',
                           title=_('Edit Contact Log for %(student_name)s', student_name=student.first_name),
                           form=form,
                           log_entry=log_entry,
                           student=student,
                           current_app=current_app)

@bp.route('/contact_log/<int:log_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_contact_log(log_id):
    log_entry = ContactLog.query.get_or_404(log_id)
    student_id = log_entry.student_id # Store before deleting for redirect
    try:
        db.session.delete(log_entry)
        db.session.commit()
        flash(_('Contact log entry has been deleted successfully.'), 'success')
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error deleting contact log {log_entry.id}: {e}")
        flash(_('Error deleting contact log: %(error)s', error=str(e)), 'danger')
    return redirect(url_for('admin.student_contact_logs', student_id=student_id))

# Message Template Management
@bp.route('/message_templates')
@login_required
@admin_required
def list_message_templates():
    templates = MessageTemplate.query.order_by(MessageTemplate.name).all()
    return render_template('admin/message_templates.html',
                           title=_('Manage Message Templates'),
                           templates=templates,
                           current_app=current_app)

@bp.route('/message_templates/add', methods=['GET', 'POST'])
@login_required
@admin_required
def add_message_template():
    form = MessageTemplateForm()
    if form.validate_on_submit():
        # Check for name uniqueness before attempting to add
        existing_template = MessageTemplate.query.filter_by(name=form.name.data.strip()).first()
        if existing_template:
            flash(_('A template with this name already exists. Please choose a different name.'), 'danger')
        else:
            new_template = MessageTemplate(
                name=form.name.data.strip(),
                template_text=form.template_text.data, # .strip() might be too aggressive for templates
                description=form.description.data.strip() if form.description.data else None
            )
            try:
                db.session.add(new_template)
                db.session.commit()
                flash(_('Message template "%(name)s" has been added successfully.', name=new_template.name), 'success')
                return redirect(url_for('admin.list_message_templates'))
            except Exception as e:
                db.session.rollback()
                current_app.logger.error(f"Error adding message template {form.name.data}: {e}")
                flash(_('Error adding message template: %(error)s', error=str(e)), 'danger')
    return render_template('admin/message_template_form.html',
                           title=_('Add New Message Template'),
                           form=form,
                           form_action_url=url_for('admin.add_message_template'),
                           current_app=current_app)

@bp.route('/message_templates/<int:template_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_message_template(template_id):
    template = MessageTemplate.query.get_or_404(template_id)
    form = MessageTemplateForm(obj=template) # Pre-populate form

    if form.validate_on_submit():
        # Check if name is being changed and if new name conflicts
        new_name = form.name.data.strip()
        if new_name != template.name:
            existing_template = MessageTemplate.query.filter(MessageTemplate.name == new_name, MessageTemplate.id != template.id).first()
            if existing_template:
                flash(_('Another template with this name already exists. Please choose a different name.'), 'danger')
                return render_template('admin/message_template_form.html',
                                   title=_('Edit Message Template'),
                                   form=form,
                                   form_action_url=url_for('admin.edit_message_template', template_id=template.id),
                                   current_app=current_app)

        template.name = new_name
        template.template_text = form.template_text.data
        template.description = form.description.data.strip() if form.description.data else None
        try:
            db.session.commit()
            flash(_('Message template "%(name)s" has been updated successfully.', name=template.name), 'success')
            return redirect(url_for('admin.list_message_templates'))
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"Error updating message template {template.name}: {e}")
            flash(_('Error updating message template: %(error)s', error=str(e)), 'danger')

    return render_template('admin/message_template_form.html',
                           title=_('Edit Message Template'),
                           form=form,
                           form_action_url=url_for('admin.edit_message_template', template_id=template.id),
                           current_app=current_app)

@bp.route('/message_templates/<int:template_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_message_template(template_id):
    template = MessageTemplate.query.get_or_404(template_id)
    try:
        db.session.delete(template)
        db.session.commit()
        flash(_('Message template "%(name)s" has been deleted successfully.', name=template.name), 'success')
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error deleting message template {template.name}: {e}")
        flash(_('Error deleting message template: %(error)s', error=str(e)), 'danger')
    return redirect(url_for('admin.list_message_templates'))

# --- Backup and Restore UI Routes ---

@bp.route('/backup-restore', methods=['GET'])
@login_required
@admin_required
def backup_restore_page():
    """Displays the main backup and restore page, listing available backups."""
    backup_folder = current_app.config.get('BACKUP_FOLDER')
    backup_files_info = []
    if backup_folder and os.path.exists(backup_folder):
        # Search for .tar.gz files, common for our backups
        backup_pattern = os.path.join(backup_folder, "pakmo_backup_*.tar.gz")
        for f_path in glob.glob(backup_pattern):
            try:
                stat = os.stat(f_path)
                backup_files_info.append({
                    'filename': os.path.basename(f_path),
                    'size': humanize.naturalsize(stat.st_size),
                    'date': datetime.fromtimestamp(stat.st_mtime).strftime('%Y-%m-%d %H:%M:%S')
                })
            except Exception as e:
                current_app.logger.error(f"Error stating backup file {f_path}: {e}")
        # Sort by date descending (newest first)
        backup_files_info.sort(key=lambda x: x['date'], reverse=True)
    else:
        flash(_("Backup folder not found or not configured properly."), "warning")

    return render_template('admin/backup_restore.html',
                           title=_('Backup & Restore'),
                           backup_files=backup_files_info,
                           current_app=current_app)

@bp.route('/backup-restore/create', methods=['POST'])
@login_required
@admin_required
def create_backup_ui():
    """Triggers a new backup creation via UI."""
    try:
        # Use subprocess to call the flask cli command
        # Ensure FLASK_APP and other necessary env vars are available to subprocess
        # Or, more robustly, call the click command function directly if possible
        # For now, subprocess is simpler if flask command is globally available or venv is sourced.
        # Assuming this runs in the same environment context as the app itself.
        # The command `flask` should be resolvable.
        process = subprocess.run(
            ['flask', 'backup-restore', 'backup'],
            capture_output=True, text=True, check=False, # check=False to handle non-zero exits manually
            env=os.environ.copy() # Pass current environment
        )

        if process.returncode == 0:
            # Success, try to find the filename from stdout (our CLI command outputs it)
            output_lines = process.stdout.splitlines()
            filename_line = next((line for line in output_lines if "Backup created successfully:" in line), None)
            filename = filename_line.split(":")[-1].strip() if filename_line else "Unknown"
            flash(_('Backup created successfully: %(filename)s', filename=filename), 'success')
            return jsonify({'status': 'success', 'message': _('Backup created successfully: %(filename)s', filename=filename), 'filename': filename})
        else:
            error_message = process.stderr or process.stdout or _("Unknown error during backup process.")
            current_app.logger.error(f"Backup creation failed via UI: {error_message}")
            flash(_('Backup creation failed: %(error)s', error=error_message), 'danger')
            return jsonify({'status': 'error', 'message': _('Backup creation failed: %(error)s', error=error_message)}), 500

    except Exception as e:
        current_app.logger.error(f"Exception during UI backup creation: {e}")
        flash(_('An unexpected error occurred during backup: %(error)s', error=str(e)), 'danger')
        return jsonify({'status': 'error', 'message': _('An unexpected error occurred: %(error)s', error=str(e))}), 500

@bp.route('/backup-restore/restore', methods=['POST'])
@login_required
@admin_required
def restore_backup_ui():
    """Triggers a restore from a backup file via UI."""
    data = request.json
    backup_filename = data.get('filename')

    if not backup_filename:
        return jsonify({'status': 'error', 'message': _('Backup filename not provided.')}), 400

    backup_folder = current_app.config.get('BACKUP_FOLDER')
    backup_filepath = os.path.join(backup_folder, secure_filename(backup_filename)) # Secure filename just in case

    if not os.path.exists(backup_filepath):
        return jsonify({'status': 'error', 'message': _('Backup file not found: %(filename)s', filename=backup_filename)}), 404

    try:
        # This command will prompt for confirmation in the CLI, which won't work here.
        # The CLI command needs to be adapted or we need a way to bypass its internal confirmation
        # if called from another trusted source like this admin UI (after UI confirmation).
        # For now, let's assume we modify the CLI or it has a --yes flag.
        # Modifying CLI is better. Let's assume `flask backup-restore restore --yes <filepath>`
        # For now, this will hang if CLI prompts. This needs to be addressed.
        #
        # **Alternative for now: The `restore_command` in `cli.py` uses `click.confirm(..., abort=True)`.
        # This means if not in a TTY or if input cannot be provided, it might abort or error.
        # A better approach for programmatic calls is to have the CLI command accept a --force or --yes flag.
        # Let's proceed assuming the CLI command will be adapted or we accept the risk of it not working smoothly if it prompts.
        # The `click.confirm` with `abort=True` will likely cause issues when called from subprocess without a TTY.
        #
        # Quick Fix Idea: The CLI's click.confirm could check an environment variable.
        # e.g., if 'PAKMO_RESTORE_CONFIRMED_VIA_UI' is set, skip prompt.
        # For now, this will likely fail or hang due to the interactive prompt.
        #
        # The solution is to ensure the CLI command can run non-interactively.
        # I will need to modify the `restore` command in `cli.py` later to accept a `--yes` flag.
        # For this step, I will write the code assuming such a flag exists.

        cmd = ['flask', 'backup-restore', 'restore', backup_filepath, '--yes'] # Assuming --yes flag

        process = subprocess.run(
            cmd,
            capture_output=True, text=True, check=False,
            env=os.environ.copy()
        )

        if process.returncode == 0:
            flash(_('Restore from %(filename)s completed successfully. Please verify application state.', filename=backup_filename), 'success')
            return jsonify({'status': 'success', 'message': _('Restore completed successfully.')})
        else:
            error_message = process.stderr or process.stdout or _("Unknown error during restore process.")
            current_app.logger.error(f"Restore from {backup_filename} failed via UI: {error_message}")
            flash(_('Restore from %(filename)s failed: %(error)s', filename=backup_filename, error=error_message), 'danger')
            return jsonify({'status': 'error', 'message': _('Restore failed: %(error)s', error=error_message)}), 500

    except Exception as e:
        current_app.logger.error(f"Exception during UI restore from {backup_filename}: {e}")
        flash(_('An unexpected error occurred during restore: %(error)s', error=str(e)), 'danger')
        return jsonify({'status': 'error', 'message': _('An unexpected error occurred during restore: %(error)s', error=str(e))}), 500
