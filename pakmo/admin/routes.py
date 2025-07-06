from flask import render_template, redirect, url_for, flash, request, jsonify # Added jsonify
from flask_login import login_required, current_user
import os # For path operations
from werkzeug.utils import secure_filename # For securing filenames
from flask import current_app # To access app.config
from ..auth.decorators import admin_required
# Temporarily adjust imports for Phase 1 migration. Many admin routes will be broken or disabled.
from ..models import User, ContactLog, MessageTemplate, SiteSetting, OrganizationalUnit, Person # Added Person
# Models not yet implemented in Phase 1: Course, CourseActivity, Enrollment, ActivityCompletion
# from ..models import Course, CourseActivity, Enrollment, ActivityCompletion
from .. import db # Import db for database operations
from . import bp
from flask_babel import _
from ..forms import AddCourseForm, EditCourseForm, CourseProgressImportForm, EditUserForm, EditContactLogForm, MessageTemplateForm, SiteSettingsForm
# from ..tasks import process_course_progress_csv # Commenting this out as tasks.py is being modified / old models

# Imports for Phase 2 Academic Models
from ..models import AcademicPeriod, EducationLevel, Subject, Course as NewCourse, School # School for populating choices
# Imports for Phase 3 Enrollment
from ..models import CourseEnrollment, Person # Person needed for student selection
# Imports for Phase 4 Roles
from ..models import SchoolMembership # Added for creating initial membership
from ..forms import AcademicPeriodForm, EducationLevelForm, SubjectForm, NewCourseForm, CourseEnrollmentForm # New forms for Phase 2 & 3

from sqlalchemy import func # For database functions like COUNT
from datetime import datetime, timedelta # For date calculations, and used for default start_date in SchoolMembership
from werkzeug.security import generate_password_hash # For hashing new user passwords
import subprocess # For calling CLI commands
import glob # For listing backup files
import humanize # For human-readable file sizes

# Example: Admin dashboard or a simple admin home page
@bp.route('/')
@login_required
@admin_required
def index():
    total_users = User.query.count() # This User is the new users table
    total_courses = 0 # Placeholder, Course model not available yet
    seven_days_ago = datetime.utcnow() - timedelta(days=7)
    recent_events_count = ContactLog.query.filter(ContactLog.contact_date >= seven_days_ago).count()
    return render_template('admin/admin_dashboard.html', # Corrected template path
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
    per_page = request.args.get('per_page', 25, type=int)
    if per_page > 100: per_page = 100
    # Querying new User model. Details of user (like name) are on Person model.
    # This list will need to be adapted to show Person details.
    users_pagination = User.query.order_by(User.id.asc()).paginate(page=page, per_page=per_page, error_out=False)
    users_list = []
    for u in users_pagination.items:
        p = Person.query.get(u.person_id) if u.person_id else None
        users_list.append({
            'id': u.id,
            'username': u.username,
            'person_id': u.person_id,
            'first_name': p.first_name if p else 'N/A',
            'last_name': p.last_name if p else '',
            'email': p.email if p and hasattr(p, 'email') else (u.username if '@' in u.username else 'N/A') # Assuming username might be email
            # Add other fields as needed, considering new structure
        })
    return render_template('admin/users.html', # Corrected template path
                           title=_('Manage Users'),
                           users=users_list, # Passing adapted list
                           pagination=users_pagination,
                           current_app=current_app)

# --- Course related routes are temporarily disabled / simplified ---
@bp.route('/courses')
@login_required
@admin_required
def list_courses():
    flash(_('Course management is temporarily disabled pending schema update.'), 'info')
    return render_template('admin/courses.html', title=_('Manage Courses'), courses=[], current_app=current_app)

@bp.route('/add_course', methods=['GET', 'POST'])
@login_required
@admin_required
def add_course():
    form = AddCourseForm() # Form might still try to validate based on old model
    flash(_('Adding courses is temporarily disabled.'), 'info')
    # Simplified logic to prevent errors
    if request.method == 'POST':
        return redirect(url_for('admin.list_courses'))
    return render_template('admin/course_form.html', title=_('Add New Course'), form=form, form_action=url_for('admin.add_course'), current_app=current_app)

@bp.route('/edit_course/<int:course_id>', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_course(course_id):
    form = EditCourseForm() # Form might still try to validate based on old model
    flash(_('Editing courses is temporarily disabled.'), 'info')
    if request.method == 'POST':
        return redirect(url_for('admin.list_courses'))
    return render_template('admin/course_form.html', title=_('Edit Course'), form=form, form_action=url_for('admin.edit_course', course_id=course_id), current_app=current_app)

@bp.route('/import_course_progress', methods=['GET', 'POST'])
@login_required
@admin_required
def import_course_progress():
    form = CourseProgressImportForm()
    # form.course_id.choices = [] # Course model not available
    flash(_('Course progress import is temporarily disabled.'), 'info')
    if request.method == 'POST':
        return redirect(url_for('admin.index'))
    return render_template('admin/import_course_progress.html', title=_('Import Course Progress'), form=form, current_app=current_app)
# --- End of temporarily disabled Course routes ---

@bp.route('/edit_user/<int:user_id>', methods=['GET', 'POST']) # user_id is for User model
@login_required
@admin_required
def edit_user(user_id): # user_id refers to the User model's ID
    is_new_user = (user_id == 0)

    person = None
    if is_new_user:
        user = User()
        person = Person()
        form_action_title = _('Add New User')
        form = EditUserForm(is_new_user=True, original_email=None) # For new user, no original_email
    else:
        user = User.query.get_or_404(user_id)
        person = Person.query.get_or_404(user.person_id) if user.person_id else None # Fetch person
        if not person: # Should not happen if data is consistent
            flash(_("Error: User record is missing associated person details."), "danger")
            return redirect(url_for('admin.list_users'))
        form_action_title = _('Edit User')
        # Pass person's email if available, or user's username as fallback for uniqueness check
        original_email_for_check = person.email if hasattr(person, 'email') and person.email else user.username
        form = EditUserForm(obj=person, is_new_user=False, original_email=original_email_for_check) # Populate form from person
        form.username.data = user.username # Explicitly set username for existing user

    # Populate department choices using OrganizationalUnit
    form.department_id.choices = [(0, _('No Department'))] + [(d.id, d.name) for d in OrganizationalUnit.query.order_by('name').all()]
    # Populate school choices for initial SchoolMembership
    form.initial_school_id.choices = [(0, _('-- Select School --'))] + [(s.id, s.name) for s in School.query.order_by('name').all()]


    if form.validate_on_submit():
        # Populate Person model
        person.first_name = form.first_name.data.strip()
        person.last_name = form.last_name.data.strip() if form.last_name.data else None
        if hasattr(person, 'email'): person.email = form.email.data.strip().lower()
        # Assuming phone_number is on Person, if your form has it
        # if hasattr(person, 'phone_number') and form.phone_number.data: person.phone_number = form.phone_number.data.strip()


        # Populate User model
        user.username = form.username.data.strip()

        # Handle password
        if form.password.data:
            user.password_hash = generate_password_hash(form.password.data)
        elif is_new_user and not user.password_hash:
             flash(_('Password is required for a new user.'), 'danger')
             # Repopulate choices before rendering
             form.initial_school_id.choices = [(0, _('-- Select School --'))] + [(s.id, s.name) for s in School.query.order_by('name').all()]
             return render_template('admin/edit_user.html', title=form_action_title, form=form, user_proxy={'person': person, 'user': user}, is_new_user=is_new_user, current_app=current_app)

        try:
            if is_new_user:
                db.session.add(person)
                db.session.flush()  # Get person.id
                user.person_id = person.id
                db.session.add(user)
                db.session.flush() # Get user.id if needed, and ensure user exists before membership

                # Create SchoolMembership for new user
                if form.initial_school_id.data and form.initial_role.data:
                    # Ensure school_id is not 0 (placeholder value)
                    if int(form.initial_school_id.data) == 0:
                        flash(_('Invalid school selected for initial membership.'), 'warning')
                        # Potentially raise error or handle differently
                    else:
                        membership = SchoolMembership(
                            person_id=person.id,
                            school_id=form.initial_school_id.data,
                            role=form.initial_role.data,
                            status='active', # Default to active
                            start_date=datetime.utcnow().date() # Default to today
                        )
                        db.session.add(membership)
                else:
                    # This case should be caught by form validators if is_new_user
                    flash(_('School and Role are required for initial membership of a new user.'), 'warning')

            else: # Existing user
                db.session.add(person) # Add person to session if modified
                db.session.add(user)   # Add user to session if modified

            db.session.commit()
            flash_message = _('User "%(username)s" (Person: %(person_name)s) processed successfully.', username=user.username, person_name=person.first_name)
            if is_new_user and form.initial_school_id.data and form.initial_role.data and int(form.initial_school_id.data) != 0 :
                flash_message += _(' Initial school membership created as %(role)s.', role=form.initial_role.data)
            flash(flash_message, 'success')
            return redirect(url_for('admin.list_users'))
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"Error processing user {user.username or 'new user'}: {e}", exc_info=True)
            flash(_('Error processing user: %(error)s', error=str(e)), 'danger')
            # Repopulate choices if error occurs
            form.initial_school_id.choices = [(0, _('-- Select School --'))] + [(s.id, s.name) for s in School.query.order_by('name').all()]


    elif request.method == 'GET':
        if not is_new_user and user.person_id and person:
            # This depends on how org unit is linked. If it's on User or SchoolMembership...
            # For now, assuming form.department_id relates to a field that might be on person or user.
            # If user.organizational_unit_id exists:
            # form.department_id.data = user.organizational_unit_id if hasattr(user, 'organizational_unit_id') and user.organizational_unit_id else 0
            pass # Logic for pre-selecting department needs to be clear based on schema
        elif is_new_user:
            form.department_id.data = 0 # Default for new user form

    # Create a proxy object for template if needed, to pass both person and user
    user_proxy = {'person': person, 'user': user, 'email': person.email if person and hasattr(person, 'email') else user.username}
    if not is_new_user: user_proxy['email'] = person.email if person and hasattr(person, 'email') else user.username

    return render_template('admin/edit_user.html', title=form_action_title, form=form, user_proxy=user_proxy, is_new_user=is_new_user, current_app=current_app)


@bp.route('/inline_edit_user', methods=['POST'])
@login_required
@admin_required
def inline_edit_user():
    # This route needs significant refactoring for Person/User split.
    # Most user-editable fields are now on Person.
    flash(_('Inline editing is temporarily disabled pending schema updates.'), 'info')
    return jsonify({'status': 'error', 'message': 'Inline editing disabled.'}), 400

@bp.route('/users/<int:user_id>/delete', methods=['POST']) # user_id is User.id
@login_required
@admin_required
def delete_user(user_id):
    user_to_delete = User.query.get_or_404(user_id)
    if user_to_delete.id == current_user.id:
        flash(_('You cannot delete your own account.'), 'danger')
        return redirect(url_for('admin.list_users'))

    person_to_delete = Person.query.get(user_to_delete.person_id) if user_to_delete.person_id else None

    try:
        # Deleting User should cascade to UserRole due to model definition.
        # SchoolMembership also has cascade delete from person_id.
        # If Person is deleted, User should be deleted by cascade from person_id FK.
        if person_to_delete:
            db.session.delete(person_to_delete) # This should cascade to User if User.person_id has ondelete='CASCADE'
        else: # Should not happen if data is consistent, but handle User deletion if no person
            db.session.delete(user_to_delete)

        db.session.commit()
        flash(_('User account for "%(username)s" and associated person data deleted.', username=user_to_delete.username), 'success')
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error deleting user {user_to_delete.username}: {e}", exc_info=True)
        flash(_('Error deleting user "%(username)s": %(error)s.', username=user_to_delete.username, error=str(e)), 'danger')
    return redirect(url_for('admin.list_users'))

@bp.route('/site_settings', methods=['GET', 'POST'])
@login_required
@admin_required
def site_settings():
    form = SiteSettingsForm()
    available_templates = [('', _('--- None (Use Convention/Fallback) ---'))] + \
                          [(tpl.name, tpl.name) for tpl in MessageTemplate.query.order_by('name').all()]
    form_fields_to_populate_choices = [
        'action_needed_whatsapp_default_template_name', 'student_dashboard_whatsapp_default_template_name',
        'template_name_for_gap_gt_14', 'template_name_for_gap_gt_7',
        'template_name_for_progress_lt_20_percent', 'template_name_for_status_not_started',
        'template_name_for_status_inactive'
    ]
    for field_name in form_fields_to_populate_choices:
        if hasattr(form, field_name): getattr(form, field_name).choices = available_templates
    if form.validate_on_submit():
        settings_to_update = {k: getattr(form, k).data for k in form_fields_to_populate_choices}
        try:
            for key, value in settings_to_update.items():
                setting = SiteSetting.query.filter_by(key=key).first()
                if not setting: setting = SiteSetting(key=key); db.session.add(setting)
                setting.value = value if value else None
            db.session.commit()
            flash(_('Site settings updated successfully.'), 'success')
            return redirect(url_for('admin.site_settings'))
        except Exception as e:
            db.session.rollback(); current_app.logger.error(f"Error site settings: {e}"); flash(_('Error: %(e)s', e=str(e)), 'danger')
    elif request.method == 'GET':
        for field_name in form_fields_to_populate_choices:
            if hasattr(form, field_name):
                setting = SiteSetting.query.filter_by(key=field_name).first()
                form[field_name].data = setting.value if setting and setting.value else ''
    return render_template('admin/site_settings.html', title=_('Site Settings'), form=form, current_app=current_app)

@bp.route('/student/<int:person_id>/contact_logs') # Changed student_id to person_id
@login_required
@admin_required
def student_contact_logs(person_id):
    person = Person.query.get_or_404(person_id)
    logs = ContactLog.query.filter_by(student_person_id=person.id).order_by(ContactLog.contact_date.desc()).all()
    student_name = f"{person.first_name} {person.last_name or ''}".strip()
    return render_template('admin/student_contact_logs.html',
                           title=_('Contact Logs for %(student_name)s', student_name=student_name),
                           student=person,
                           logs=logs,
                           current_app=current_app)

@bp.route('/contact_log/<int:log_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_contact_log(log_id):
    log_entry = ContactLog.query.get_or_404(log_id)
    person = Person.query.get_or_404(log_entry.student_person_id)
    form = EditContactLogForm(obj=log_entry)
    if form.validate_on_submit():
        log_entry.method = form.method.data.strip() if form.method.data else None
        log_entry.reason = form.reason.data.strip() if form.reason.data else None
        log_entry.notes = form.notes.data.strip() if form.notes.data else None
        try:
            db.session.commit(); flash(_('Contact log updated.'), 'success')
            return redirect(url_for('admin.student_contact_logs', person_id=log_entry.student_person_id)) # Use person_id
        except Exception as e:
            db.session.rollback(); current_app.logger.error(f"Err contact log {log_entry.id}: {e}"); flash(_('Err: %(e)s', e=str(e)), 'danger')
    student_name = f"{person.first_name} {person.last_name or ''}".strip()
    return render_template('admin/edit_contact_log.html',
                           title=_('Edit Contact Log for %(student_name)s', student_name=student_name),
                           form=form, log_entry=log_entry, student=person, current_app=current_app)

@bp.route('/contact_log/<int:log_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_contact_log(log_id):
    log_entry = ContactLog.query.get_or_404(log_id)
    student_person_id = log_entry.student_person_id
    try:
        db.session.delete(log_entry); db.session.commit(); flash(_('Contact log deleted.'), 'success')
    except Exception as e:
        db.session.rollback(); current_app.logger.error(f"Err del contact log {log_entry.id}: {e}"); flash(_('Err: %(e)s', e=str(e)), 'danger')
    return redirect(url_for('admin.student_contact_logs', person_id=student_person_id)) # Use person_id

@bp.route('/message_templates')
@login_required
@admin_required
def list_message_templates():
    templates = MessageTemplate.query.order_by(MessageTemplate.name).all()
    return render_template('admin/message_templates.html', title=_('Manage Message Templates'), templates=templates, current_app=current_app)

@bp.route('/message_templates/add', methods=['GET', 'POST'])
@login_required
@admin_required
def add_message_template():
    form = MessageTemplateForm()
    if form.validate_on_submit():
        existing_template = MessageTemplate.query.filter_by(name=form.name.data.strip()).first()
        if existing_template: flash(_('Template name exists.'), 'danger')
        else:
            new_template = MessageTemplate(name=form.name.data.strip(), template_text=form.template_text.data, description=form.description.data.strip() if form.description.data else None)
            try:
                db.session.add(new_template); db.session.commit(); flash(_('Template added.'), 'success')
                return redirect(url_for('admin.list_message_templates'))
            except Exception as e:
                db.session.rollback(); current_app.logger.error(f"Err add template {form.name.data}: {e}"); flash(_('Err: %(e)s', e=str(e)), 'danger')
    return render_template('admin/message_template_form.html', title=_('Add Message Template'), form=form, form_action_url=url_for('admin.add_message_template'), current_app=current_app)

@bp.route('/message_templates/<int:template_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_message_template(template_id):
    template = MessageTemplate.query.get_or_404(template_id)
    form = MessageTemplateForm(obj=template)
    if form.validate_on_submit():
        new_name = form.name.data.strip()
        if new_name != template.name and MessageTemplate.query.filter(MessageTemplate.name == new_name, MessageTemplate.id != template.id).first():
            flash(_('Another template name exists.'), 'danger')
        else:
            template.name = new_name
            template.template_text = form.template_text.data
            template.description = form.description.data.strip() if form.description.data else None
            try:
                db.session.commit(); flash(_('Template updated.'), 'success')
                return redirect(url_for('admin.list_message_templates'))
            except Exception as e:
                db.session.rollback(); current_app.logger.error(f"Err update template {template.name}: {e}"); flash(_('Err: %(e)s', e=str(e)), 'danger')
    return render_template('admin/message_template_form.html', title=_('Edit Message Template'), form=form, form_action_url=url_for('admin.edit_message_template', template_id=template.id), current_app=current_app)

@bp.route('/message_templates/<int:template_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_message_template(template_id):
    template = MessageTemplate.query.get_or_404(template_id)
    try:
        db.session.delete(template); db.session.commit(); flash(_('Template deleted.'), 'success')
    except Exception as e:
        db.session.rollback(); current_app.logger.error(f"Err del template {template.name}: {e}"); flash(_('Err: %(e)s', e=str(e)), 'danger')
    return redirect(url_for('admin.list_message_templates'))

from ..backup_utils import perform_backup, perform_restore
import tempfile
from flask import send_file, after_this_request

@bp.route('/backup-restore', methods=['GET'])
@login_required
@admin_required
def backup_restore_page():
    return render_template('admin/backup_restore.html', title=_('Backup & Restore'), current_app=current_app)

@bp.route('/backup-restore/create', methods=['GET'])
@login_required
@admin_required
def create_backup_ui():
    db_uri = current_app.config.get('SQLALCHEMY_DATABASE_URI')
    upload_folder = current_app.config.get('UPLOAD_FOLDER')
    try:
        with tempfile.TemporaryDirectory() as temp_dir:
            backup_archive_path = perform_backup(db_uri, upload_folder, temp_dir)
            backup_filename = os.path.basename(backup_archive_path)
            @after_this_request
            def remove_file(response):
                return response
            return send_file(backup_archive_path, as_attachment=True, download_name=backup_filename, mimetype='application/gzip')
    except Exception as e:
        current_app.logger.error(f"Backup creation failed: {e}", exc_info=True)
        flash(_('Backup failed: %(e)s', e=str(e)), 'danger')
        return redirect(url_for('admin.backup_restore_page'))

@bp.route('/backup-restore/restore', methods=['POST'])
@login_required
@admin_required
def restore_backup_ui():
    if 'backup_file' not in request.files: flash(_('No file selected.'), 'danger'); return redirect(url_for('admin.backup_restore_page'))
    file = request.files['backup_file']
    if file.filename == '': flash(_('No file selected.'), 'danger'); return redirect(url_for('admin.backup_restore_page'))
    if file:
        original_filename = secure_filename(file.filename)
        temp_dir = tempfile.mkdtemp()
        temp_uploaded_backup_path = os.path.join(temp_dir, original_filename)
        try:
            file.save(temp_uploaded_backup_path)
            db_uri = current_app.config.get('SQLALCHEMY_DATABASE_URI')
            upload_folder_target = current_app.config.get('UPLOAD_FOLDER')
            perform_restore(temp_uploaded_backup_path, db_uri, upload_folder_target)
            flash(_('Restore from "%(filename)s" successful.', filename=original_filename), 'success')
        except Exception as e:
            current_app.logger.error(f"Restore failed: {e}", exc_info=True)
            flash(_('Restore from "%(filename)s" failed: %(e)s', filename=original_filename, e=str(e)), 'danger')
        finally:
            try: import shutil; shutil.rmtree(temp_dir)
            except Exception as e_clean: current_app.logger.error(f"Err cleaning temp dir {temp_dir}: {e_clean}")
        return redirect(url_for('admin.backup_restore_page'))
    flash(_('Invalid file or no file.'), 'danger'); return redirect(url_for('admin.backup_restore_page'))

# --- Academic Period CRUD ---
@bp.route('/academic-periods')
@login_required
@admin_required
def list_academic_periods():
    periods = AcademicPeriod.query.join(School).order_by(School.name, AcademicPeriod.start_date.desc()).all()
    return render_template('admin/academic_periods.html', title=_('Academic Periods'), periods=periods, current_app=current_app)

@bp.route('/academic-periods/add', methods=['GET', 'POST'])
@login_required
@admin_required
def add_academic_period():
    form = AcademicPeriodForm()
    form.school_id.choices = [(s.id, s.name) for s in School.query.order_by('name').all()]
    # Parent period choices should be filtered by the selected school ideally, or be system-wide if parent_id is not school-specific
    form.parent_id.choices = [(0, _('--- None (Top Level) ---'))] + [(p.id, f"{p.name} ({p.school.name})") for p in AcademicPeriod.query.join(School).order_by(School.name, AcademicPeriod.name).all()]

    if form.validate_on_submit():
        period = AcademicPeriod(
            name=form.name.data,
            school_id=form.school_id.data,
            start_date=form.start_date.data,
            end_date=form.end_date.data,
            parent_id=form.parent_id.data if form.parent_id.data > 0 else None
        )
        try:
            db.session.add(period)
            db.session.commit()
            flash(_('Academic period "%(name)s" added successfully.', name=period.name), 'success')
            return redirect(url_for('admin.list_academic_periods'))
        except Exception as e:
            db.session.rollback()
            flash(_('Error adding academic period: %(error)s', error=str(e)), 'danger')
            current_app.logger.error(f"Error adding academic period: {e}", exc_info=True)

    return render_template('admin/academic_period_form.html', title=_('Add Academic Period'), form=form, current_app=current_app)

@bp.route('/academic-periods/<int:period_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_academic_period(period_id):
    period = AcademicPeriod.query.get_or_404(period_id)
    form = AcademicPeriodForm(obj=period)
    form.school_id.choices = [(s.id, s.name) for s in School.query.order_by('name').all()]
    # Exclude current period from its own parent choices
    form.parent_id.choices = [(0, _('--- None (Top Level) ---'))] + \
                             [(p.id, f"{p.name} ({p.school.name})") for p in AcademicPeriod.query.join(School).filter(AcademicPeriod.id != period_id).order_by(School.name, AcademicPeriod.name).all()]

    if form.validate_on_submit():
        period.name = form.name.data
        period.school_id = form.school_id.data
        period.start_date = form.start_date.data
        period.end_date = form.end_date.data
        # Prevent setting period as its own parent
        parent_id_data = form.parent_id.data if form.parent_id.data and form.parent_id.data > 0 else None
        if parent_id_data == period.id:
            flash(_('An academic period cannot be its own parent.'), 'danger')
        else:
            period.parent_id = parent_id_data
            try:
                db.session.commit()
                flash(_('Academic period "%(name)s" updated successfully.', name=period.name), 'success')
                return redirect(url_for('admin.list_academic_periods'))
            except Exception as e:
                db.session.rollback()
                flash(_('Error updating academic period: %(error)s', error=str(e)), 'danger')
                current_app.logger.error(f"Error updating academic period {period_id}: {e}", exc_info=True)

    return render_template('admin/academic_period_form.html', title=_('Edit Academic Period'), form=form, period=period, current_app=current_app)

@bp.route('/academic-periods/<int:period_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_academic_period(period_id):
    period = AcademicPeriod.query.get_or_404(period_id)
    try:
        # Check for child periods or linked courses before deleting if direct deletion is problematic
        # For now, relying on potential DB cascade or error if relations exist and not handled by cascade.
        db.session.delete(period)
        db.session.commit()
        flash(_('Academic period "%(name)s" deleted successfully.', name=period.name), 'success')
    except Exception as e:
        db.session.rollback()
        flash(_('Error deleting academic period: %(error)s. It might be in use.', error=str(e)), 'danger')
        current_app.logger.error(f"Error deleting academic period {period_id}: {e}", exc_info=True)
    return redirect(url_for('admin.list_academic_periods'))

# --- Education Level CRUD ---
@bp.route('/education-levels')
@login_required
@admin_required
def list_education_levels():
    levels = EducationLevel.query.join(School).order_by(School.name, EducationLevel.name).all()
    return render_template('admin/education_levels.html', title=_('Education Levels'), levels=levels, current_app=current_app)

@bp.route('/education-levels/add', methods=['GET', 'POST'])
@login_required
@admin_required
def add_education_level():
    form = EducationLevelForm()
    form.school_id.choices = [(s.id, s.name) for s in School.query.order_by('name').all()]
    form.parent_id.choices = [(0, _('--- None (Top Level) ---'))] + [(el.id, f"{el.name} ({el.school.name})") for el in EducationLevel.query.join(School).order_by(School.name, EducationLevel.name).all()]

    if form.validate_on_submit():
        level = EducationLevel(
            name=form.name.data,
            school_id=form.school_id.data,
            level_type_name=form.level_type_name.data,
            parent_id=form.parent_id.data if form.parent_id.data > 0 else None,
            is_enrollable=form.is_enrollable.data
        )
        try:
            db.session.add(level)
            db.session.commit()
            flash(_('Education level "%(name)s" added successfully.', name=level.name), 'success')
            return redirect(url_for('admin.list_education_levels'))
        except Exception as e:
            db.session.rollback()
            flash(_('Error adding education level: %(error)s', error=str(e)), 'danger')
            current_app.logger.error(f"Error adding education level: {e}", exc_info=True)

    return render_template('admin/education_level_form.html', title=_('Add Education Level'), form=form, current_app=current_app)

@bp.route('/education-levels/<int:level_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_education_level(level_id):
    level = EducationLevel.query.get_or_404(level_id)
    form = EducationLevelForm(obj=level)
    form.school_id.choices = [(s.id, s.name) for s in School.query.order_by('name').all()]
    form.parent_id.choices = [(0, _('--- None (Top Level) ---'))] + \
                             [(el.id, f"{el.name} ({el.school.name})") for el in EducationLevel.query.join(School).filter(EducationLevel.id != level_id).order_by(School.name, EducationLevel.name).all()]

    if form.validate_on_submit():
        level.name = form.name.data
        level.school_id = form.school_id.data
        level.level_type_name = form.level_type_name.data
        parent_id_data = form.parent_id.data if form.parent_id.data and form.parent_id.data > 0 else None
        if parent_id_data == level.id:
            flash(_('An education level cannot be its own parent.'), 'danger')
        else:
            level.parent_id = parent_id_data
            level.is_enrollable = form.is_enrollable.data
            try:
                db.session.commit()
                flash(_('Education level "%(name)s" updated successfully.', name=level.name), 'success')
                return redirect(url_for('admin.list_education_levels'))
            except Exception as e:
                db.session.rollback()
                flash(_('Error updating education level: %(error)s', error=str(e)), 'danger')
                current_app.logger.error(f"Error updating education level {level_id}: {e}", exc_info=True)

    return render_template('admin/education_level_form.html', title=_('Edit Education Level'), form=form, level=level, current_app=current_app)

@bp.route('/education-levels/<int:level_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_education_level(level_id):
    level = EducationLevel.query.get_or_404(level_id)
    try:
        db.session.delete(level)
        db.session.commit()
        flash(_('Education level "%(name)s" deleted successfully.', name=level.name), 'success')
    except Exception as e:
        db.session.rollback()
        flash(_('Error deleting education level: %(error)s. It might be in use or have child levels.', error=str(e)), 'danger')
        current_app.logger.error(f"Error deleting education level {level_id}: {e}", exc_info=True)
    return redirect(url_for('admin.list_education_levels'))

# --- Subject CRUD ---
@bp.route('/subjects')
@login_required
@admin_required
def list_subjects():
    subjects = Subject.query.join(School).order_by(School.name, Subject.name).all()
    return render_template('admin/subjects.html', title=_('Subjects'), subjects=subjects, current_app=current_app)

@bp.route('/subjects/add', methods=['GET', 'POST'])
@login_required
@admin_required
def add_subject():
    form = SubjectForm()
    form.school_id.choices = [(s.id, s.name) for s in School.query.order_by('name').all()]
    if form.validate_on_submit():
        subject = Subject(
            name=form.name.data,
            school_id=form.school_id.data,
            code=form.code.data
        )
        try:
            db.session.add(subject)
            db.session.commit()
            flash(_('Subject "%(name)s" added successfully.', name=subject.name), 'success')
            return redirect(url_for('admin.list_subjects'))
        except Exception as e:
            db.session.rollback()
            # Check for unique constraint violation (specific to SQLAlchemy and backend)
            if "UNIQUE constraint failed" in str(e) or "Duplicate entry" in str(e): # Adapt based on actual DB error
                 flash(_('A subject with this name already exists for this school.'), 'danger')
            else:
                flash(_('Error adding subject: %(error)s', error=str(e)), 'danger')
            current_app.logger.error(f"Error adding subject: {e}", exc_info=True)

    return render_template('admin/subject_form.html', title=_('Add Subject'), form=form, current_app=current_app)

@bp.route('/subjects/<int:subject_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_subject(subject_id):
    subject = Subject.query.get_or_404(subject_id)
    form = SubjectForm(obj=subject)
    form.school_id.choices = [(s.id, s.name) for s in School.query.order_by('name').all()]
    if form.validate_on_submit():
        subject.name = form.name.data
        subject.school_id = form.school_id.data
        subject.code = form.code.data
        try:
            db.session.commit()
            flash(_('Subject "%(name)s" updated successfully.', name=subject.name), 'success')
            return redirect(url_for('admin.list_subjects'))
        except Exception as e:
            db.session.rollback()
            if "UNIQUE constraint failed" in str(e) or "Duplicate entry" in str(e):
                 flash(_('A subject with this name already exists for this school.'), 'danger')
            else:
                flash(_('Error updating subject: %(error)s', error=str(e)), 'danger')
            current_app.logger.error(f"Error updating subject {subject_id}: {e}", exc_info=True)

    return render_template('admin/subject_form.html', title=_('Edit Subject'), form=form, subject=subject, current_app=current_app)

@bp.route('/subjects/<int:subject_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_subject(subject_id):
    subject = Subject.query.get_or_404(subject_id)
    try:
        db.session.delete(subject)
        db.session.commit()
        flash(_('Subject "%(name)s" deleted successfully.', name=subject.name), 'success')
    except Exception as e:
        db.session.rollback()
        flash(_('Error deleting subject: %(error)s. It might be in use by courses.', error=str(e)), 'danger')
        current_app.logger.error(f"Error deleting subject {subject_id}: {e}", exc_info=True)
    return redirect(url_for('admin.list_subjects'))

# --- New Course CRUD (courses_new table) ---
@bp.route('/new-courses') # Differentiate from old /courses if that's still active
@login_required
@admin_required
def list_new_courses():
    # Joining with related tables for display
    courses = NewCourse.query \
                .join(School, NewCourse.school_id == School.id) \
                .join(AcademicPeriod, NewCourse.academic_period_id == AcademicPeriod.id) \
                .join(Subject, NewCourse.subject_id == Subject.id) \
                .outerjoin(EducationLevel, NewCourse.education_level_id == EducationLevel.id) \
                .outerjoin(Person, NewCourse.teacher_person_id == Person.id) \
                .order_by(School.name, AcademicPeriod.start_date.desc(), Subject.name, NewCourse.name).all()
    return render_template('admin/new_courses.html', title=_('Courses (New)'), courses=courses, current_app=current_app)

@bp.route('/new-courses/add', methods=['GET', 'POST'])
@login_required
@admin_required
def add_new_course():
    form = NewCourseForm()
    form.school_id.choices = [(s.id, s.name) for s in School.query.order_by('name').all()]
    # Dependent dropdowns (AcademicPeriod, Subject, EducationLevel) might be populated via JS based on school_id,
    # or show all for simplicity in this first pass.
    form.academic_period_id.choices = [(ap.id, f"{ap.name} ({ap.school.name})") for ap in AcademicPeriod.query.join(School).order_by(School.name, AcademicPeriod.name).all()]
    form.subject_id.choices = [(s.id, f"{s.name} ({s.school.name})") for s in Subject.query.join(School).order_by(School.name, Subject.name).all()]
    form.education_level_id.choices = [(0, _('--- None ---'))] + [(el.id, f"{el.name} ({el.school.name})") for el in EducationLevel.query.join(School).order_by(School.name, EducationLevel.name).all()]

    # Populate teacher choices - filter by 'teacher' role and active status.
    # This assumes that when adding a course, the school_id might not be selected yet, or could change.
    # A more dynamic approach would be to update teacher choices via JS when school_id changes.
    # For now, list all active teachers, or teachers from a specific school if form.school_id.data is available (e.g. on GET for edit).
    teacher_query = Person.query.join(SchoolMembership).filter(SchoolMembership.role == 'teacher', SchoolMembership.status == 'active')
    # If form.school_id.data is available and valid (e.g. editing existing course, or if school is pre-selected)
    # This part is tricky on initial load of ADD form if school is not yet picked.
    # We'll populate with all teachers initially, and rely on validation or JS updates later if cross-school assignment is an issue.
    # However, for consistency, let's assume school_id should be selected first or is known.
    # For now, the choices will list all active teachers. The admin must ensure teacher belongs to the course's school.
    # A better approach for future: an AJAX call to update teachers when school_id field changes.
    form.teacher_person_id.choices = [(0, _('--- Select Teacher ---'))] + \
                                     [(p.id, f"{p.first_name} {p.last_name or ''} (ID: {p.id})")
                                      for p in teacher_query.order_by(Person.last_name, Person.first_name).all()]


    if form.validate_on_submit():
        # Additional validation: Ensure selected teacher (if any) belongs to the selected course's school
        if form.teacher_person_id.data and form.teacher_person_id.data > 0:
            teacher_person = Person.query.get(form.teacher_person_id.data)
            school_id_for_course = form.school_id.data
            is_teacher_in_school = SchoolMembership.query.filter_by(
                person_id=teacher_person.id,
                school_id=school_id_for_course,
                role='teacher',
                status='active'
            ).first()
            if not is_teacher_in_school:
                flash(_("The selected teacher is not an active teacher at the selected school. Please assign a teacher from the course's school."), "danger")
                # Need to repopulate other dynamic fields if we return here
                form.school_id.choices = [(s.id, s.name) for s in School.query.order_by('name').all()] # Repopulate
                form.academic_period_id.choices = [(ap.id, f"{ap.name} ({ap.school.name})") for ap in AcademicPeriod.query.join(School).order_by(School.name, AcademicPeriod.name).all()]
                form.subject_id.choices = [(s.id, f"{s.name} ({s.school.name})") for s in Subject.query.join(School).order_by(School.name, Subject.name).all()]
                form.education_level_id.choices = [(0, _('--- None ---'))] + [(el.id, f"{el.name} ({el.school.name})") for el in EducationLevel.query.join(School).order_by(School.name, EducationLevel.name).all()]
                # Repopulate teacher choices as well
                current_teacher_choices_query = Person.query.join(SchoolMembership).filter(SchoolMembership.role == 'teacher', SchoolMembership.status == 'active')
                if school_id_for_course: # Try to filter by selected school if available
                     current_teacher_choices_query = current_teacher_choices_query.filter(SchoolMembership.school_id == school_id_for_course)
                form.teacher_person_id.choices = [(0, _('--- Select Teacher ---'))] + \
                                                 [(p.id, f"{p.first_name} {p.last_name or ''} (ID: {p.id})")
                                                  for p in current_teacher_choices_query.order_by(Person.last_name, Person.first_name).all()]
                return render_template('admin/new_course_form.html', title=_('Add New Course'), form=form, current_app=current_app)

        course = NewCourse(
            name=form.name.data,
            school_id=form.school_id.data,
            academic_period_id=form.academic_period_id.data,
            subject_id=form.subject_id.data,
            education_level_id=form.education_level_id.data if form.education_level_id.data > 0 else None,
            teacher_person_id=form.teacher_person_id.data if form.teacher_person_id.data > 0 else None,
            description=form.description.data
        )
        try:
            db.session.add(course)
            db.session.commit()
            flash(_('Course "%(name)s" added successfully.', name=course.name), 'success')
            return redirect(url_for('admin.list_new_courses'))
        except Exception as e:
            db.session.rollback()
            flash(_('Error adding course: %(error)s', error=str(e)), 'danger')
            current_app.logger.error(f"Error adding new course: {e}", exc_info=True)

    return render_template('admin/new_course_form.html', title=_('Add New Course'), form=form, current_app=current_app)

@bp.route('/new-courses/<int:course_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_new_course(course_id):
    course = NewCourse.query.get_or_404(course_id)
    form = NewCourseForm(obj=course)
    form.school_id.choices = [(s.id, s.name) for s in School.query.order_by('name').all()]
    form.academic_period_id.choices = [(ap.id, f"{ap.name} ({ap.school.name})") for ap in AcademicPeriod.query.join(School).order_by(School.name, AcademicPeriod.name).all()]
    form.subject_id.choices = [(s.id, f"{s.name} ({s.school.name})") for s in Subject.query.join(School).order_by(School.name, Subject.name).all()]
    form.education_level_id.choices = [(0, _('--- None ---'))] + [(el.id, f"{el.name} ({el.school.name})") for el in EducationLevel.query.join(School).order_by(School.name, EducationLevel.name).all()]

    # Populate teacher choices - filter by 'teacher' role and active status.
    # When editing, we can filter by the current course's school.
    teacher_query = Person.query.join(SchoolMembership).filter(SchoolMembership.role == 'teacher', SchoolMembership.status == 'active')
    if course.school_id: # Filter teachers by the course's school
        teacher_query = teacher_query.filter(SchoolMembership.school_id == course.school_id)
    form.teacher_person_id.choices = [(0, _('--- Select Teacher ---'))] + \
                                     [(p.id, f"{p.first_name} {p.last_name or ''} (ID: {p.id})")
                                      for p in teacher_query.order_by(Person.last_name, Person.first_name).all()]


    if form.validate_on_submit():
        # Additional validation: Ensure selected teacher (if any) belongs to the selected course's school
        if form.teacher_person_id.data and form.teacher_person_id.data > 0:
            teacher_person = Person.query.get(form.teacher_person_id.data)
            school_id_for_course = form.school_id.data # This is the potentially new school_id from the form
            is_teacher_in_school = SchoolMembership.query.filter_by(
                person_id=teacher_person.id,
                school_id=school_id_for_course,
                role='teacher',
                status='active'
            ).first()
            if not is_teacher_in_school:
                flash(_("The selected teacher is not an active teacher at the selected school. Please assign a teacher from the course's school."), "danger")
                # Repopulate other dynamic fields
                form.school_id.choices = [(s.id, s.name) for s in School.query.order_by('name').all()]
                form.academic_period_id.choices = [(ap.id, f"{ap.name} ({ap.school.name})") for ap in AcademicPeriod.query.join(School).order_by(School.name, AcademicPeriod.name).all()]
                form.subject_id.choices = [(s.id, f"{s.name} ({s.school.name})") for s in Subject.query.join(School).order_by(School.name, Subject.name).all()]
                form.education_level_id.choices = [(0, _('--- None ---'))] + [(el.id, f"{el.name} ({el.school.name})") for el in EducationLevel.query.join(School).order_by(School.name, EducationLevel.name).all()]
                # Repopulate teacher choices, attempting to filter by the (potentially new) school from the form
                current_teacher_choices_query = Person.query.join(SchoolMembership).filter(SchoolMembership.role == 'teacher', SchoolMembership.status == 'active')
                if school_id_for_course:
                     current_teacher_choices_query = current_teacher_choices_query.filter(SchoolMembership.school_id == school_id_for_course)
                form.teacher_person_id.choices = [(0, _('--- Select Teacher ---'))] + \
                                                 [(p.id, f"{p.first_name} {p.last_name or ''} (ID: {p.id})")
                                                  for p in current_teacher_choices_query.order_by(Person.last_name, Person.first_name).all()]
                return render_template('admin/new_course_form.html', title=_('Edit New Course'), form=form, course=course, current_app=current_app)

        course.name = form.name.data
        course.school_id = form.school_id.data
        course.academic_period_id = form.academic_period_id.data
        course.subject_id = form.subject_id.data
        course.education_level_id = form.education_level_id.data if form.education_level_id.data > 0 else None
        course.teacher_person_id = form.teacher_person_id.data if form.teacher_person_id.data > 0 else None
        course.description = form.description.data
        try:
            db.session.commit()
            flash(_('Course "%(name)s" updated successfully.', name=course.name), 'success')
            return redirect(url_for('admin.list_new_courses'))
        except Exception as e:
            db.session.rollback()
            flash(_('Error updating course: %(error)s', error=str(e)), 'danger')
            current_app.logger.error(f"Error updating new course {course_id}: {e}", exc_info=True)

    return render_template('admin/new_course_form.html', title=_('Edit New Course'), form=form, course=course, current_app=current_app)

@bp.route('/new-courses/<int:course_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_new_course(course_id):
    course = NewCourse.query.get_or_404(course_id)
    try:
        db.session.delete(course)
        db.session.commit()
        flash(_('Course "%(name)s" deleted successfully.', name=course.name), 'success')
    except Exception as e:
        db.session.rollback()
        flash(_('Error deleting course: %(error)s. It might be in use.', error=str(e)), 'danger')
        current_app.logger.error(f"Error deleting new course {course_id}: {e}", exc_info=True)
    return redirect(url_for('admin.list_new_courses'))

# --- Course Enrollment CRUD (Phase 3) ---

def populate_enrollment_form_choices(form, school_id_filter=None):
    """Helper to populate choices for student and course dropdowns."""
    # Students: Filter by active 'student' role via SchoolMembership.
    # If school_id_filter is provided, filter students for that specific school.
    student_query = Person.query.join(SchoolMembership) \
        .filter(SchoolMembership.role == 'student', SchoolMembership.status == 'active')

    course_query = NewCourse.query.join(School) # Join school to display school name

    if school_id_filter:
        student_query = student_query.filter(SchoolMembership.school_id == school_id_filter)
        course_query = course_query.filter(NewCourse.school_id == school_id_filter)

    # Add school name to student display if helpful, esp. if not filtering by school_id_filter
    # For now, keeping it simple. If students from multiple schools can be enrolled in any course,
    # then displaying student's school might be good. But typically enrollment is within the same school.

    students = student_query.order_by(Person.last_name, Person.first_name).all()
    form.student_person_id.choices = [(0, _('--- Select Student ---'))] + \
                                     [(p.id, f"{p.first_name} {p.last_name or ''} (ID: {p.id})") # Consider adding (School: {p.school_memberships_association[0].school.name}) if ambiguous
                                      for p in students]

    courses = course_query.order_by(School.name, NewCourse.name).all()
    form.course_id.choices = [(0, _('--- Select Course ---'))] + \
                             [(c.id, f"{c.name} ({c.school.name})")
                              for c in courses]
    return form

@bp.route('/course-enrollments')
@login_required
@admin_required
def list_course_enrollments():
    page = request.args.get('page', 1, type=int)
    per_page = 20 # Or from request.args

    # Fetching enrollments with student and course details
    enrollments_query = CourseEnrollment.query \
        .join(Person, CourseEnrollment.student_person_id == Person.id) \
        .join(NewCourse, CourseEnrollment.course_id == NewCourse.id) \
        .join(School, CourseEnrollment.school_id == School.id) \
        .options(db.joinedload(CourseEnrollment.student_person), db.joinedload(CourseEnrollment.course).joinedload(NewCourse.school)) \
        .order_by(School.name, NewCourse.name, Person.last_name, Person.first_name)

    enrollments_pagination = enrollments_query.paginate(page=page, per_page=per_page, error_out=False)

    return render_template('admin/course_enrollments.html',
                           title=_('Course Enrollments'),
                           enrollments_pagination=enrollments_pagination,
                           current_app=current_app)

@bp.route('/course-enrollments/add', methods=['GET', 'POST'])
@bp.route('/new-courses/<int:course_id>/enrollments/add', methods=['GET', 'POST']) # Allow adding enrollment from a course context
@login_required
@admin_required
def add_course_enrollment(course_id=None):
    form = CourseEnrollmentForm()

    # If coming from a specific course, pre-select it and filter students/courses by that course's school
    target_course = None
    if course_id:
        target_course = NewCourse.query.get_or_404(course_id)
        form.course_id.data = target_course.id
        populate_enrollment_form_choices(form, school_id_filter=target_course.school_id)
    else:
        populate_enrollment_form_choices(form)

    if form.validate_on_submit():
        # Ensure the selected course exists and get its school_id
        selected_course = NewCourse.query.get(form.course_id.data)
        if not selected_course:
            flash(_("Invalid course selected."), "danger")
            # Repopulate form choices before rendering again
            if target_course: populate_enrollment_form_choices(form, school_id_filter=target_course.school_id)
            else: populate_enrollment_form_choices(form)
            return render_template('admin/course_enrollment_form.html', title=_('Add Course Enrollment'), form=form, current_app=current_app)

        enrollment = CourseEnrollment(
            student_person_id=form.student_person_id.data,
            course_id=form.course_id.data,
            school_id=selected_course.school_id, # Get school_id from the selected course
            enrollment_date=form.enrollment_date.data,
            status=form.status.data,
            final_grade=form.final_grade.data if form.final_grade.data else None
        )
        try:
            db.session.add(enrollment)
            db.session.commit()
            student = Person.query.get(enrollment.student_person_id)
            flash(_('Enrollment for %(student_name)s in %(course_name)s added successfully.',
                  student_name=f"{student.first_name} {student.last_name}", course_name=selected_course.name), 'success')
            return redirect(url_for('admin.list_course_enrollments'))
        except Exception as e:
            db.session.rollback()
            if "UNIQUE constraint failed" in str(e) and "uq_student_course_enrollment" in str(e):
                flash(_('This student is already enrolled in this course.'), 'danger')
            else:
                flash(_('Error adding enrollment: %(error)s', error=str(e)), 'danger')
            current_app.logger.error(f"Error adding course enrollment: {e}", exc_info=True)
            # Repopulate form choices before rendering again
            if target_course: populate_enrollment_form_choices(form, school_id_filter=target_course.school_id)
            else: populate_enrollment_form_choices(form)

    return render_template('admin/course_enrollment_form.html', title=_('Add Course Enrollment'), form=form, current_app=current_app, target_course=target_course)

@bp.route('/course-enrollments/<int:enrollment_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_course_enrollment(enrollment_id):
    enrollment = CourseEnrollment.query.options(db.joinedload(CourseEnrollment.course)).get_or_404(enrollment_id)
    form = CourseEnrollmentForm(obj=enrollment)

    # Populate choices, potentially filtering by the enrollment's school
    populate_enrollment_form_choices(form, school_id_filter=enrollment.school_id)

    if form.validate_on_submit():
        # Ensure the selected course exists and get its school_id
        selected_course = NewCourse.query.get(form.course_id.data)
        if not selected_course:
            flash(_("Invalid course selected."), "danger")
            populate_enrollment_form_choices(form, school_id_filter=enrollment.school_id) # Repopulate
            return render_template('admin/course_enrollment_form.html', title=_('Edit Course Enrollment'), form=form, enrollment=enrollment, current_app=current_app)

        enrollment.student_person_id = form.student_person_id.data
        enrollment.course_id = form.course_id.data
        enrollment.school_id = selected_course.school_id # Update school_id if course (and thus school) changed
        enrollment.enrollment_date = form.enrollment_date.data
        enrollment.status = form.status.data
        enrollment.final_grade = form.final_grade.data if form.final_grade.data else None
        try:
            db.session.commit()
            student = Person.query.get(enrollment.student_person_id)
            flash(_('Enrollment for %(student_name)s in %(course_name)s updated successfully.',
                  student_name=f"{student.first_name} {student.last_name}", course_name=selected_course.name), 'success')
            return redirect(url_for('admin.list_course_enrollments'))
        except Exception as e:
            db.session.rollback()
            if "UNIQUE constraint failed" in str(e) and "uq_student_course_enrollment" in str(e):
                flash(_('This student is already enrolled in this course (possibly another enrollment record).'), 'danger')
            else:
                flash(_('Error updating enrollment: %(error)s', error=str(e)), 'danger')
            current_app.logger.error(f"Error updating course enrollment {enrollment_id}: {e}", exc_info=True)
            populate_enrollment_form_choices(form, school_id_filter=enrollment.school_id) # Repopulate

    return render_template('admin/course_enrollment_form.html', title=_('Edit Course Enrollment'), form=form, enrollment=enrollment, current_app=current_app)

@bp.route('/course-enrollments/<int:enrollment_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_course_enrollment(enrollment_id):
    enrollment = CourseEnrollment.query.get_or_404(enrollment_id)
    student = Person.query.get(enrollment.student_person_id) # For flash message
    course = NewCourse.query.get(enrollment.course_id)      # For flash message
    student_name = f"{student.first_name} {student.last_name}" if student else "Unknown Student"
    course_name = course.name if course else "Unknown Course"
    try:
        db.session.delete(enrollment)
        db.session.commit()
        flash(_('Enrollment for %(student_name)s in %(course_name)s deleted successfully.', student_name=student_name, course_name=course_name), 'success')
    except Exception as e:
        db.session.rollback()
        flash(_('Error deleting enrollment: %(error)s.', error=str(e)), 'danger')
        current_app.logger.error(f"Error deleting course enrollment {enrollment_id}: {e}", exc_info=True)
    return redirect(url_for('admin.list_course_enrollments'))

# --- SchoolMembership Read-Only List View (Phase 4) ---
@bp.route('/school-memberships')
@login_required
@admin_required
def list_school_memberships():
    page = request.args.get('page', 1, type=int)
    per_page = 25  # Or from request.args

    memberships_query = SchoolMembership.query \
        .join(Person, SchoolMembership.person_id == Person.id) \
        .join(School, SchoolMembership.school_id == School.id) \
        .options(db.joinedload(SchoolMembership.person), db.joinedload(SchoolMembership.school)) \
        .order_by(School.name, Person.last_name, Person.first_name, SchoolMembership.role)

    memberships_pagination = memberships_query.paginate(page=page, per_page=per_page, error_out=False)

    return render_template('admin/school_memberships.html',
                           title=_('School Memberships'),
                           memberships_pagination=memberships_pagination,
                           current_app=current_app)
