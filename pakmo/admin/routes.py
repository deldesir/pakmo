from flask import render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
import os
from werkzeug.utils import secure_filename
from flask import current_app
from ..auth.decorators import admin_required
from ..models import (User, ContactLog, MessageTemplate, SiteSetting, OrganizationalUnit, Person,
                    School, AcademicPeriod, EducationLevel, Subject, Course as NewCourse,
                    CourseEnrollment, SchoolMembership, GradeScale, GradeScaleLevel,
                    EvaluationType, CourseEvaluation, StudentGrade, CourseSection, Attendance)
from .. import db
from . import bp
from flask_babel import _
from .forms import (AddCourseForm, EditCourseForm, CourseProgressImportForm, EditUserForm,  # Updated import
                    EditContactLogForm, MessageTemplateForm, SiteSettingsForm, AcademicPeriodForm,
                    EducationLevelForm, SubjectForm, NewCourseForm, CourseEnrollmentForm,
                    GradeScaleForm, EvaluationTypeForm, CourseEvaluationForm, GradeBookForm,
                    CourseSectionForm, SelectAttendanceCriteriaForm, BulkAttendanceForm, StudentAttendanceEntryForm,
                    StudentReportSelectionForm, CoursePerformanceSelectionForm)

from sqlalchemy import func
from sqlalchemy.orm import joinedload
from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash
import subprocess
import glob
import humanize
import io
import csv
from flask import make_response
from pakmo.reporting.pdf_generators import generate_student_academic_performance_pdf, generate_course_performance_pdf


@bp.route('/')
@login_required
@admin_required
def index():
    total_users = User.query.count()
    total_courses = 0
    seven_days_ago = datetime.utcnow() - timedelta(days=7)
    recent_events_count = ContactLog.query.filter(ContactLog.contact_date >= seven_days_ago).count()
    return render_template('admin/admin_dashboard.html',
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
    users_pagination = User.query.order_by(User.id.asc()).paginate(page=page, per_page=per_page, error_out=False)
    users_list = []
    for u in users_pagination.items:
        p = Person.query.get(u.person_id) if u.person_id else None
        is_student = False
        if p:
            student_membership = SchoolMembership.query.filter_by(
                person_id=p.id,
                role='student',
                status='active'
            ).first()
            if student_membership:
                is_student = True

        users_list.append({
            'id': u.id,
            'username': u.username,
            'person_id': p.id if p else None,
            'first_name': p.first_name if p else _('N/A'),
            'last_name': p.last_name if p else '',
            'email': p.email if p and hasattr(p, 'email') else (u.username if '@' in u.username else _('N/A')),
            'is_student': is_student
        })
    return render_template('admin/users.html',
                           title=_('Manage Users'),
                           users=users_list,
                           pagination=users_pagination,
                           current_app=current_app)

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
    form = AddCourseForm()
    flash(_('Adding courses is temporarily disabled.'), 'info')
    if request.method == 'POST':
        return redirect(url_for('admin.list_courses'))
    return render_template('admin/course_form.html', title=_('Add New Course'), form=form, form_action=url_for('admin.add_course'), current_app=current_app)

@bp.route('/edit_course/<int:course_id>', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_course(course_id):
    form = EditCourseForm()
    flash(_('Editing courses is temporarily disabled.'), 'info')
    if request.method == 'POST':
        return redirect(url_for('admin.list_courses'))
    return render_template('admin/course_form.html', title=_('Edit Course'), form=form, form_action=url_for('admin.edit_course', course_id=course_id), current_app=current_app)

@bp.route('/import_course_progress', methods=['GET', 'POST'])
@login_required
@admin_required
def import_course_progress():
    form = CourseProgressImportForm()
    flash(_('Course progress import is temporarily disabled.'), 'info')
    if request.method == 'POST':
        return redirect(url_for('admin.index'))
    return render_template('admin/import_course_progress.html', title=_('Import Course Progress'), form=form, current_app=current_app)

@bp.route('/edit_user/<int:user_id>', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_user(user_id):
    is_new_user = (user_id == 0)
    person = None
    if is_new_user:
        user = User()
        person = Person()
        form_action_title = _('Add New User')
        form = EditUserForm(is_new_user=True, original_email=None)
    else:
        user = User.query.get_or_404(user_id)
        person = Person.query.get_or_404(user.person_id) if user.person_id else None
        if not person:
            flash(_("Error: User record is missing associated person details."), "danger")
            return redirect(url_for('admin.list_users'))
        form_action_title = _('Edit User')
        original_email_for_check = person.email if hasattr(person, 'email') and person.email else user.username
        form = EditUserForm(obj=person, is_new_user=False, original_email=original_email_for_check)
        form.username.data = user.username

    # Corrected field name from department_id to organizational_unit_id
    form.organizational_unit_id.choices = [(0, _('No Department'))] + [(d.id, d.name) for d in OrganizationalUnit.query.order_by('name').all()]
    form.initial_school_id.choices = [(0, _('-- Select School --'))] + [(s.id, s.name) for s in School.query.order_by('name').all()]

    if form.validate_on_submit():
        person.first_name = form.first_name.data.strip()
        person.last_name = form.last_name.data.strip() if form.last_name.data else None
        if hasattr(person, 'email'): person.email = form.email.data.strip().lower()
        user.username = form.username.data.strip()
        if form.password.data:
            user.password_hash = generate_password_hash(form.password.data)
        elif is_new_user and not user.password_hash:
             flash(_('Password is required for a new user.'), 'danger')
             form.initial_school_id.choices = [(0, _('-- Select School --'))] + [(s.id, s.name) for s in School.query.order_by('name').all()]
             return render_template('admin/edit_user.html', title=form_action_title, form=form, user_proxy={'person': person, 'user': user}, is_new_user=is_new_user, current_app=current_app)
        try:
            if is_new_user:
                db.session.add(person)
                db.session.flush()
                user.person_id = person.id
                db.session.add(user)
                db.session.flush()
                if form.initial_school_id.data and form.initial_role.data:
                    if int(form.initial_school_id.data) == 0:
                        flash(_('Invalid school selected for initial membership.'), 'warning')
                    else:
                        membership = SchoolMembership(
                            person_id=person.id,
                            school_id=form.initial_school_id.data,
                            role=form.initial_role.data,
                            status='active',
                            start_date=datetime.utcnow().date()
                        )
                        db.session.add(membership)
                else:
                    flash(_('School and Role are required for initial membership of a new user.'), 'warning')
            else:
                db.session.add(person)
                db.session.add(user)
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
            form.initial_school_id.choices = [(0, _('-- Select School --'))] + [(s.id, s.name) for s in School.query.order_by('name').all()]
    elif request.method == 'GET':
        if not is_new_user and user.person_id and person:
            # For existing users, populate organizational_unit_id if person has one
            # This requires User model to have a relationship to OrganizationalUnit or Person to have it.
            # Assuming Person might have an organizational_unit_id or similar.
            # If OrganizationalUnit is linked via User or Person, need to fetch it.
            # For now, if we want to pre-select, we need to know how it's linked.
            # The EditUserForm has `organizational_unit_id` which implies it should be set on Person or User.
            # Let's assume Person.organizational_unit_id exists or is what's intended:
            if hasattr(person, 'organizational_unit_id') and person.organizational_unit_id:
                form.organizational_unit_id.data = person.organizational_unit_id
            else: # Default to No Department if not set or not applicable
                form.organizational_unit_id.data = 0
            pass # Other fields are populated by obj=person or direct assignment like username
        elif is_new_user:
            form.organizational_unit_id.data = 0 # Default to No Department for new user
    user_proxy = {'person': person, 'user': user, 'email': person.email if person and hasattr(person, 'email') else user.username}
    if not is_new_user: user_proxy['email'] = person.email if person and hasattr(person, 'email') else user.username
    return render_template('admin/edit_user.html', title=form_action_title, form=form, user_proxy=user_proxy, is_new_user=is_new_user, current_app=current_app)

@bp.route('/inline_edit_user', methods=['POST'])
@login_required
@admin_required
def inline_edit_user():
    flash(_('Inline editing is temporarily disabled pending schema updates.'), 'info')
    return jsonify({'status': 'error', 'message': 'Inline editing disabled.'}), 400

@bp.route('/users/<int:user_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_user(user_id):
    user_to_delete = User.query.get_or_404(user_id)
    if user_to_delete.id == current_user.id:
        flash(_('You cannot delete your own account.'), 'danger')
        return redirect(url_for('admin.list_users'))
    person_to_delete = Person.query.get(user_to_delete.person_id) if user_to_delete.person_id else None
    try:
        if person_to_delete:
            db.session.delete(person_to_delete)
        else:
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

@bp.route('/student/<int:person_id>/contact_logs')
@login_required
@admin_required
def student_contact_logs(person_id):
    person = Person.query.get_or_404(person_id)
    logs = ContactLog.query.filter_by(student_person_id=person.id).order_by(ContactLog.contact_date.desc()).all()
    student_name = f"{person.first_name} {person.last_name or ''}".strip()
    student_enrollments = person.course_enrollments \
                            .join(NewCourse, CourseEnrollment.course_id == NewCourse.id) \
                            .join(AcademicPeriod, NewCourse.academic_period_id == AcademicPeriod.id) \
                            .options(
                                db.joinedload(CourseEnrollment.course).joinedload(NewCourse.academic_period),
                                db.joinedload(CourseEnrollment.course).joinedload(NewCourse.subject)
                             )\
                            .order_by(AcademicPeriod.start_date.desc(), NewCourse.name).all()
    return render_template('admin/student_contact_logs.html',
                           title=_('Contact Logs & Enrollments for %(student_name)s', student_name=student_name),
                           student=person,
                           logs=logs,
                           enrollments=student_enrollments,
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
            return redirect(url_for('admin.student_contact_logs', person_id=log_entry.student_person_id))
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
    return redirect(url_for('admin.student_contact_logs', person_id=student_person_id))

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
    form.parent_id.choices = [(0, _('--- None (Top Level) ---'))] + \
                             [(p.id, f"{p.name} ({p.school.name})") for p in AcademicPeriod.query.join(School).filter(AcademicPeriod.id != period_id).order_by(School.name, AcademicPeriod.name).all()]
    if form.validate_on_submit():
        period.name = form.name.data
        period.school_id = form.school_id.data
        period.start_date = form.start_date.data
        period.end_date = form.end_date.data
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
        db.session.delete(period)
        db.session.commit()
        flash(_('Academic period "%(name)s" deleted successfully.', name=period.name), 'success')
    except Exception as e:
        db.session.rollback()
        flash(_('Error deleting academic period: %(error)s. It might be in use.', error=str(e)), 'danger')
        current_app.logger.error(f"Error deleting academic period {period_id}: {e}", exc_info=True)
    return redirect(url_for('admin.list_academic_periods'))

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
            if "UNIQUE constraint failed" in str(e) or "Duplicate entry" in str(e):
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

@bp.route('/new-courses')
@login_required
@admin_required
def list_new_courses():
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
    form.academic_period_id.choices = [(ap.id, f"{ap.name} ({ap.school.name})") for ap in AcademicPeriod.query.join(School).order_by(School.name, AcademicPeriod.name).all()]
    form.subject_id.choices = [(s.id, f"{s.name} ({s.school.name})") for s in Subject.query.join(School).order_by(School.name, Subject.name).all()]
    form.education_level_id.choices = [(0, _('--- None ---'))] + [(el.id, f"{el.name} ({el.school.name})") for el in EducationLevel.query.join(School).order_by(School.name, EducationLevel.name).all()]
    teacher_query = Person.query.join(SchoolMembership).filter(SchoolMembership.role == 'teacher', SchoolMembership.status == 'active')
    form.teacher_person_id.choices = [(0, _('--- Select Teacher ---'))] + \
                                     [(p.id, f"{p.first_name} {p.last_name or ''} (ID: {p.id})")
                                      for p in teacher_query.order_by(Person.last_name, Person.first_name).all()]
    course_evaluations = []
    course_sections = []
    if form.validate_on_submit():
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
                form.school_id.choices = [(s.id, s.name) for s in School.query.order_by('name').all()]
                form.academic_period_id.choices = [(ap.id, f"{ap.name} ({ap.school.name})") for ap in AcademicPeriod.query.join(School).order_by(School.name, AcademicPeriod.name).all()]
                form.subject_id.choices = [(s.id, f"{s.name} ({s.school.name})") for s in Subject.query.join(School).order_by(School.name, Subject.name).all()]
                form.education_level_id.choices = [(0, _('--- None ---'))] + [(el.id, f"{el.name} ({el.school.name})") for el in EducationLevel.query.join(School).order_by(School.name, EducationLevel.name).all()]
                current_teacher_choices_query = Person.query.join(SchoolMembership).filter(SchoolMembership.role == 'teacher', SchoolMembership.status == 'active')
                if school_id_for_course:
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
    teacher_query = Person.query.join(SchoolMembership).filter(SchoolMembership.role == 'teacher', SchoolMembership.status == 'active')
    if course.school_id:
        teacher_query = teacher_query.filter(SchoolMembership.school_id == course.school_id)
    form.teacher_person_id.choices = [(0, _('--- Select Teacher ---'))] + \
                                     [(p.id, f"{p.first_name} {p.last_name or ''} (ID: {p.id})")
                                      for p in teacher_query.order_by(Person.last_name, Person.first_name).all()]
    course_evaluations = CourseEvaluation.query.filter_by(course_id=course.id)\
                                           .join(EvaluationType)\
                                           .options(db.joinedload(CourseEvaluation.evaluation_type))\
                                           .order_by(CourseEvaluation.due_date.desc(), CourseEvaluation.name).all()
    course_sections = CourseSection.query.filter_by(course_id=course.id)\
                                     .outerjoin(Person, CourseSection.teacher_person_id == Person.id)\
                                     .options(db.joinedload(CourseSection.teacher))\
                                     .order_by(CourseSection.section_identifier).all()
    if form.validate_on_submit():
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
                form.school_id.choices = [(s.id, s.name) for s in School.query.order_by('name').all()]
                form.academic_period_id.choices = [(ap.id, f"{ap.name} ({ap.school.name})") for ap in AcademicPeriod.query.join(School).order_by(School.name, AcademicPeriod.name).all()]
                form.subject_id.choices = [(s.id, f"{s.name} ({s.school.name})") for s in Subject.query.join(School).order_by(School.name, Subject.name).all()]
                form.education_level_id.choices = [(0, _('--- None ---'))] + [(el.id, f"{el.name} ({el.school.name})") for el in EducationLevel.query.join(School).order_by(School.name, EducationLevel.name).all()]
                current_teacher_choices_query = Person.query.join(SchoolMembership).filter(SchoolMembership.role == 'teacher', SchoolMembership.status == 'active')
                if school_id_for_course:
                     current_teacher_choices_query = current_teacher_choices_query.filter(SchoolMembership.school_id == school_id_for_course)
                form.teacher_person_id.choices = [(0, _('--- Select Teacher ---'))] + \
                                                 [(p.id, f"{p.first_name} {p.last_name or ''} (ID: {p.id})")
                                                  for p in current_teacher_choices_query.order_by(Person.last_name, Person.first_name).all()]
                return render_template('admin/new_course_form.html', title=_('Edit New Course'), form=form, course=course, evaluations=course_evaluations, sections=course_sections, current_app=current_app)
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
    return render_template('admin/new_course_form.html', title=_('Edit New Course'), form=form, course=course, evaluations=course_evaluations, sections=course_sections, current_app=current_app)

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

def populate_enrollment_form_choices(form, school_id_filter=None):
    student_query = Person.query.join(SchoolMembership) \
        .filter(SchoolMembership.role == 'student', SchoolMembership.status == 'active')
    course_query = NewCourse.query.join(School)
    if school_id_filter:
        student_query = student_query.filter(SchoolMembership.school_id == school_id_filter)
        course_query = course_query.filter(NewCourse.school_id == school_id_filter)
    students = student_query.order_by(Person.last_name, Person.first_name).all()
    form.student_person_id.choices = [(0, _('--- Select Student ---'))] + \
                                     [(p.id, f"{p.first_name} {p.last_name or ''} (ID: {p.id})")
                                      for p in students]
    courses = course_query.order_by(School.name, NewCourse.name).all()
    form.course_id.choices = [(0, _('--- Select Course ---'))] + \
                             [(c.id, f"{c.name} ({c.school.name})")
                              for c in courses]
    form.course_section_id.choices = [(0, _('-- Select Section (If Applicable) --'))]
    if school_id_filter:
        pass
    return form

@bp.route('/course-enrollments')
@login_required
@admin_required
def list_course_enrollments():
    page = request.args.get('page', 1, type=int)
    per_page = 20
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
@bp.route('/new-courses/<int:course_id>/enrollments/add', methods=['GET', 'POST'])
@login_required
@admin_required
def add_course_enrollment(course_id=None):
    form = CourseEnrollmentForm()
    target_course_for_sections = None
    if course_id:
        target_course = NewCourse.query.get_or_404(course_id)
        form.course_id.data = target_course.id
        form.course_id.render_kw = {'disabled': True}
        populate_enrollment_form_choices(form, school_id_filter=target_course.school_id)
        target_course_for_sections = target_course
    elif form.course_id.data and form.course_id.data > 0:
        target_course_for_sections = NewCourse.query.get(form.course_id.data)
        populate_enrollment_form_choices(form, school_id_filter=target_course_for_sections.school_id if target_course_for_sections else None)
    else:
        populate_enrollment_form_choices(form)
    if target_course_for_sections:
        form.course_section_id.choices = [(0, _('-- Select Section (Optional) --'))] + \
            [(s.id, s.section_identifier) for s in CourseSection.query.filter_by(course_id=target_course_for_sections.id).order_by('section_identifier').all()]
    else:
        form.course_section_id.choices = [(0, _('-- Select Course First --'))]
    if form.validate_on_submit():
        selected_course = NewCourse.query.get(form.course_id.data)
        if not selected_course:
            flash(_("Invalid course selected."), "danger"); return redirect(url_for('admin.list_course_enrollments'))
        selected_section_id = form.course_section_id.data if form.course_section_id.data and form.course_section_id.data > 0 else None
        if selected_section_id:
            section = CourseSection.query.filter_by(id=selected_section_id, course_id=selected_course.id).first()
            if not section:
                flash(_("Invalid section selected for the chosen course."), "danger")
                if course_id: cf = NewCourse.query.get_or_404(course_id); populate_enrollment_form_choices(form, cf.school_id)
                else: populate_enrollment_form_choices(form)
                if selected_course: form.course_section_id.choices = [(0, _('-- Select Section (Optional) --'))] + [(s.id, s.section_identifier) for s in CourseSection.query.filter_by(course_id=selected_course.id).order_by('section_identifier').all()]
                else: form.course_section_id.choices = [(0, _('-- Select Course First --'))]
                return render_template('admin/course_enrollment_form.html', title=_('Add Course Enrollment'), form=form, current_app=current_app, target_course=target_course if course_id else None)
        enrollment = CourseEnrollment(
            student_person_id=form.student_person_id.data,
            course_id=selected_course.id,
            course_section_id=selected_section_id,
            school_id=selected_course.school_id,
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
            if "UNIQUE constraint failed" in str(e) and "uq_student_course_enrollment" in str(e): # This constraint might change with sections
                flash(_('This student is already enrolled in this course/section.'), 'danger')
            else:
                flash(_('Error adding enrollment: %(error)s', error=str(e)), 'danger')
            current_app.logger.error(f"Error adding course enrollment: {e}", exc_info=True)
            if target_course: populate_enrollment_form_choices(form, school_id_filter=target_course.school_id)
            else: populate_enrollment_form_choices(form)
    return render_template('admin/course_enrollment_form.html', title=_('Add Course Enrollment'), form=form, current_app=current_app, target_course=target_course if course_id else None)


@bp.route('/course-enrollments/<int:enrollment_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_course_enrollment(enrollment_id):
    enrollment = CourseEnrollment.query.options(db.joinedload(CourseEnrollment.course)).get_or_404(enrollment_id)
    form = CourseEnrollmentForm(obj=enrollment)
    populate_enrollment_form_choices(form, school_id_filter=enrollment.course.school_id)
    form.course_id.render_kw = {'disabled': True}
    form.student_person_id.render_kw = {'disabled': True}
    form.course_section_id.choices = [(0, _('-- Select Section (Optional) --'))] + \
        [(s.id, s.section_identifier) for s in CourseSection.query.filter_by(course_id=enrollment.course_id).order_by('section_identifier').all()]
    if request.method == 'GET':
        form.course_section_id.data = enrollment.course_section_id if enrollment.course_section_id else 0
    if form.validate_on_submit():
        selected_section_id = form.course_section_id.data if form.course_section_id.data and form.course_section_id.data > 0 else None
        if selected_section_id:
            section = CourseSection.query.filter_by(id=selected_section_id, course_id=enrollment.course_id).first()
            if not section:
                flash(_("Invalid section selected for the course."), "danger")
                populate_enrollment_form_choices(form, school_id_filter=enrollment.course.school_id)
                form.course_section_id.choices = [(0, _('-- Select Section (Optional) --'))] + \
                    [(s.id, s.section_identifier) for s in CourseSection.query.filter_by(course_id=enrollment.course_id).order_by('section_identifier').all()]
                return render_template('admin/course_enrollment_form.html', title=_('Edit Course Enrollment'), form=form, enrollment=enrollment, current_app=current_app)
        enrollment.course_section_id = selected_section_id
        enrollment.enrollment_date = form.enrollment_date.data
        enrollment.status = form.status.data
        enrollment.final_grade = form.final_grade.data if form.final_grade.data else None
        try:
            db.session.commit()
            student = Person.query.get(enrollment.student_person_id) # For flash message
            selected_course = enrollment.course # For flash message
            flash(_('Enrollment for %(student_name)s in %(course_name)s updated successfully.',
                  student_name=f"{student.first_name} {student.last_name}", course_name=selected_course.name), 'success')
            return redirect(url_for('admin.list_course_enrollments'))
        except Exception as e:
            db.session.rollback()
            # Check for specific unique constraint violation if applicable (e.g., uq_student_section_enrollment)
            if "UNIQUE constraint failed" in str(e) and ("uq_student_section_enrollment" in str(e) or "uq_student_course_enrollment" in str(e)): # Adapt if constraint name changes
                flash(_('This student is already enrolled in this course/section (or another constraint violated).'), 'danger')
            else:
                flash(_('Error updating enrollment: %(error)s', error=str(e)), 'danger')
            current_app.logger.error(f"Error updating course enrollment {enrollment_id}: {e}", exc_info=True)
            populate_enrollment_form_choices(form, school_id_filter=enrollment.course.school_id)
    return render_template('admin/course_enrollment_form.html', title=_('Edit Course Enrollment'), form=form, enrollment=enrollment, current_app=current_app)

@bp.route('/course-enrollments/<int:enrollment_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_course_enrollment(enrollment_id):
    enrollment = CourseEnrollment.query.get_or_404(enrollment_id)
    student = Person.query.get(enrollment.student_person_id)
    course = NewCourse.query.get(enrollment.course_id)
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

@bp.route('/school-memberships')
@login_required
@admin_required
def list_school_memberships():
    page = request.args.get('page', 1, type=int)
    per_page = 25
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

from ..models import GradeScale, GradeScaleLevel
from .forms import GradeScaleForm # Corrected import

@bp.route('/grade-scales')
@login_required
@admin_required
def list_grade_scales():
    scales = GradeScale.query.outerjoin(School).order_by(School.name, GradeScale.name).all()
    return render_template('admin/grade_scales.html', title=_('Grade Scales'), scales=scales, current_app=current_app)

@bp.route('/grade-scales/add', methods=['GET', 'POST'])
@login_required
@admin_required
def add_grade_scale():
    form = GradeScaleForm()
    form.school_id.choices = [(0, _('System-Wide Scale'))] + [(s.id, s.name) for s in School.query.order_by('name').all()]
    if 'add_grade_level' in request.form:
        form.levels.append_entry()
        return render_template('admin/grade_scale_form.html', title=_('Add Grade Scale'), form=form, current_app=current_app)
    if form.validate_on_submit():
        grade_scale = GradeScale(
            name=form.name.data,
            description=form.description.data,
            scale_type=form.scale_type.data,
            school_id=form.school_id.data if form.school_id.data and form.school_id.data > 0 else None
        )
        db.session.add(grade_scale)
        try:
            db.session.flush()
            for level_form_data in form.levels.data:
                if not level_form_data['label']:
                    continue
                level = GradeScaleLevel(
                    grade_scale_id=grade_scale.id,
                    label=level_form_data['label'],
                    numeric_value=level_form_data.get('numeric_value'),
                    min_score_inclusive=level_form_data.get('min_score_inclusive'),
                    max_score_exclusive=level_form_data.get('max_score_exclusive'),
                    is_passing_grade=level_form_data.get('is_passing_grade', True)
                )
                db.session.add(level)
            db.session.commit()
            flash(_('Grade Scale "%(name)s" added successfully.', name=grade_scale.name), 'success')
            return redirect(url_for('admin.list_grade_scales'))
        except Exception as e:
            db.session.rollback()
            flash(_('Error adding grade scale: %(error)s', error=str(e)), 'danger')
            current_app.logger.error(f"Error adding grade scale: {e}", exc_info=True)
            form.school_id.choices = [(0, _('System-Wide Scale'))] + [(s.id, s.name) for s in School.query.order_by('name').all()]
    return render_template('admin/grade_scale_form.html', title=_('Add Grade Scale'), form=form, current_app=current_app)

@bp.route('/grade-scales/<int:scale_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_grade_scale(scale_id):
    grade_scale = GradeScale.query.get_or_404(scale_id)
    form = GradeScaleForm(obj=grade_scale)
    form.school_id.choices = [(0, _('System-Wide Scale'))] + [(s.id, s.name) for s in School.query.order_by('name').all()]
    if request.method == 'GET':
        form.school_id.data = grade_scale.school_id if grade_scale.school_id else 0
        while len(form.levels.entries) > 0:
            form.levels.pop_entry()
        for level in grade_scale.grade_scale_levels.order_by(GradeScaleLevel.id).all():
            form.levels.append_entry(level)
    if 'add_grade_level' in request.form:
        form.levels.append_entry()
        form.school_id.choices = [(0, _('System-Wide Scale'))] + [(s.id, s.name) for s in School.query.order_by('name').all()]
        if not form.school_id.data and grade_scale.school_id:
            form.school_id.data = grade_scale.school_id
        elif not form.school_id.data:
             form.school_id.data = 0
        return render_template('admin/grade_scale_form.html', title=_('Edit Grade Scale'), form=form, grade_scale=grade_scale, current_app=current_app)
    if form.validate_on_submit():
        grade_scale.name = form.name.data
        grade_scale.description = form.description.data
        grade_scale.scale_type = form.scale_type.data
        grade_scale.school_id = form.school_id.data if form.school_id.data and form.school_id.data > 0 else None
        try:
            for existing_level in GradeScaleLevel.query.filter_by(grade_scale_id=grade_scale.id).all():
                db.session.delete(existing_level)
            db.session.flush()
            for level_form_data in form.levels.data:
                if not level_form_data['label']:
                    continue
                level = GradeScaleLevel(
                    grade_scale_id=grade_scale.id,
                    label=level_form_data['label'],
                    numeric_value=level_form_data.get('numeric_value'),
                    min_score_inclusive=level_form_data.get('min_score_inclusive'),
                    max_score_exclusive=level_form_data.get('max_score_exclusive'),
                    is_passing_grade=level_form_data.get('is_passing_grade', True)
                )
                db.session.add(level)
            db.session.commit()
            flash(_('Grade Scale "%(name)s" updated successfully.', name=grade_scale.name), 'success')
            return redirect(url_for('admin.list_grade_scales'))
        except Exception as e:
            db.session.rollback()
            flash(_('Error updating grade scale: %(error)s', error=str(e)), 'danger')
            current_app.logger.error(f"Error updating grade scale {scale_id}: {e}", exc_info=True)
            form.school_id.choices = [(0, _('System-Wide Scale'))] + [(s.id, s.name) for s in School.query.order_by('name').all()]
    return render_template('admin/grade_scale_form.html', title=_('Edit Grade Scale'), form=form, grade_scale=grade_scale, current_app=current_app)

@bp.route('/grade-scales/<int:scale_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_grade_scale(scale_id):
    grade_scale = GradeScale.query.get_or_404(scale_id)
    try:
        db.session.delete(grade_scale)
        db.session.commit()
        flash(_('Grade Scale "%(name)s" and its levels deleted successfully.', name=grade_scale.name), 'success')
    except Exception as e:
        db.session.rollback()
        flash(_('Error deleting grade scale: %(error)s. It might be in use by courses or evaluations.', error=str(e)), 'danger')
        current_app.logger.error(f"Error deleting grade scale {scale_id}: {e}", exc_info=True)
    return redirect(url_for('admin.list_grade_scales'))

from ..models import EvaluationType
from .forms import EvaluationTypeForm # Corrected import

@bp.route('/evaluation-types')
@login_required
@admin_required
def list_evaluation_types():
    types = EvaluationType.query.outerjoin(School).order_by(School.name, EvaluationType.name).all()
    return render_template('admin/evaluation_types.html', title=_('Evaluation Types'), types=types, current_app=current_app)

@bp.route('/evaluation-types/add', methods=['GET', 'POST'])
@login_required
@admin_required
def add_evaluation_type():
    form = EvaluationTypeForm()
    form.school_id.choices = [(0, _('System-Wide Type'))] + [(s.id, s.name) for s in School.query.order_by('name').all()]
    if form.validate_on_submit():
        eval_type = EvaluationType(
            name=form.name.data,
            description=form.description.data,
            default_weight=form.default_weight.data,
            school_id=form.school_id.data if form.school_id.data and form.school_id.data > 0 else None
        )
        try:
            db.session.add(eval_type)
            db.session.commit()
            flash(_('Evaluation Type "%(name)s" added successfully.', name=eval_type.name), 'success')
            return redirect(url_for('admin.list_evaluation_types'))
        except Exception as e:
            db.session.rollback()
            if "UNIQUE constraint failed" in str(e) or "Duplicate entry" in str(e):
                 flash(_('An evaluation type with this name already exists for this school (or as a system-wide type).'), 'danger')
            else:
                flash(_('Error adding evaluation type: %(error)s', error=str(e)), 'danger')
            current_app.logger.error(f"Error adding evaluation type: {e}", exc_info=True)
            form.school_id.choices = [(0, _('System-Wide Type'))] + [(s.id, s.name) for s in School.query.order_by('name').all()]
    return render_template('admin/evaluation_type_form.html', title=_('Add Evaluation Type'), form=form, current_app=current_app)

@bp.route('/evaluation-types/<int:type_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_evaluation_type(type_id):
    eval_type = EvaluationType.query.get_or_404(type_id)
    form = EvaluationTypeForm(obj=eval_type)
    form.school_id.choices = [(0, _('System-Wide Type'))] + [(s.id, s.name) for s in School.query.order_by('name').all()]
    if request.method == 'GET':
        form.school_id.data = eval_type.school_id if eval_type.school_id else 0
    if form.validate_on_submit():
        eval_type.name = form.name.data
        eval_type.description = form.description.data
        eval_type.default_weight = form.default_weight.data
        eval_type.school_id = form.school_id.data if form.school_id.data and form.school_id.data > 0 else None
        try:
            db.session.commit()
            flash(_('Evaluation Type "%(name)s" updated successfully.', name=eval_type.name), 'success')
            return redirect(url_for('admin.list_evaluation_types'))
        except Exception as e:
            db.session.rollback()
            if "UNIQUE constraint failed" in str(e) or "Duplicate entry" in str(e):
                 flash(_('An evaluation type with this name already exists for this school (or as a system-wide type).'), 'danger')
            else:
                flash(_('Error updating evaluation type: %(error)s', error=str(e)), 'danger')
            current_app.logger.error(f"Error updating evaluation type {type_id}: {e}", exc_info=True)
            form.school_id.choices = [(0, _('System-Wide Type'))] + [(s.id, s.name) for s in School.query.order_by('name').all()]
    return render_template('admin/evaluation_type_form.html', title=_('Edit Evaluation Type'), form=form, eval_type=eval_type, current_app=current_app)

@bp.route('/evaluation-types/<int:type_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_evaluation_type(type_id):
    eval_type = EvaluationType.query.get_or_404(type_id)
    try:
        db.session.delete(eval_type)
        db.session.commit()
        flash(_('Evaluation Type "%(name)s" deleted successfully.', name=eval_type.name), 'success')
    except Exception as e:
        db.session.rollback()
        flash(_('Error deleting evaluation type: %(error)s. It might be in use by course evaluations.', error=str(e)), 'danger')
        current_app.logger.error(f"Error deleting evaluation type {type_id}: {e}", exc_info=True)
    return redirect(url_for('admin.list_evaluation_types'))

from ..models import CourseEvaluation, StudentGrade
from .forms import CourseEvaluationForm, GradeBookForm, StudentGradeEntryForm # Corrected import

def populate_course_evaluation_form_choices(form, school_id):
    form.evaluation_type_id.choices = [(0, _('-- Select Type --'))] + \
        [(et.id, f"{et.name} ({_('School')}: {et.school.name if et.school else _('System')})")
         for et in EvaluationType.query.filter((EvaluationType.school_id == school_id) | (EvaluationType.school_id == None))
         .outerjoin(School, EvaluationType.school_id == School.id)
         .order_by(School.name, EvaluationType.name).all()]
    form.grade_scale_id.choices = [(0, _('-- Select Scale (Optional) --'))] + \
        [(gs.id, f"{gs.name} ({_('School')}: {gs.school.name if gs.school else _('System')})")
         for gs in GradeScale.query.filter((GradeScale.school_id == school_id) | (GradeScale.school_id == None))
         .outerjoin(School, GradeScale.school_id == School.id)
         .order_by(School.name, GradeScale.name).all()]
    return form

@bp.route('/new-courses/<int:course_id>/evaluations/add', methods=['GET', 'POST'])
@login_required
@admin_required
def add_course_evaluation(course_id):
    course = NewCourse.query.get_or_404(course_id)
    form = CourseEvaluationForm()
    form = populate_course_evaluation_form_choices(form, course.school_id)
    if form.validate_on_submit():
        evaluation = CourseEvaluation(
            course_id=course.id,
            name=form.name.data,
            description=form.description.data,
            evaluation_type_id=form.evaluation_type_id.data,
            grade_scale_id=form.grade_scale_id.data if form.grade_scale_id.data and form.grade_scale_id.data > 0 else None,
            max_score=form.max_score.data,
            due_date=form.due_date.data,
            weight_in_course=form.weight_in_course.data
        )
        try:
            db.session.add(evaluation)
            db.session.commit()
            flash(_('Evaluation "%(name)s" for course "%(course_name)s" added successfully.', name=evaluation.name, course_name=course.name), 'success')
            return redirect(url_for('admin.edit_new_course', course_id=course.id))
        except Exception as e:
            db.session.rollback()
            flash(_('Error adding evaluation: %(error)s', error=str(e)), 'danger')
            current_app.logger.error(f"Error adding course evaluation for course {course_id}: {e}", exc_info=True)
            form = populate_course_evaluation_form_choices(form, course.school_id)
    return render_template('admin/course_evaluation_form.html', title=_('Add Evaluation to Course'), form=form, course=course, current_app=current_app)

@bp.route('/new-courses/<int:course_id>/evaluations/<int:eval_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_course_evaluation(course_id, eval_id):
    course = NewCourse.query.get_or_404(course_id)
    evaluation = CourseEvaluation.query.filter_by(id=eval_id, course_id=course.id).first_or_404()
    form = CourseEvaluationForm(obj=evaluation)
    form = populate_course_evaluation_form_choices(form, course.school_id)
    if request.method == 'GET':
        form.grade_scale_id.data = evaluation.grade_scale_id if evaluation.grade_scale_id else 0
    if form.validate_on_submit():
        evaluation.name = form.name.data
        evaluation.description = form.description.data
        evaluation.evaluation_type_id = form.evaluation_type_id.data
        evaluation.grade_scale_id = form.grade_scale_id.data if form.grade_scale_id.data and form.grade_scale_id.data > 0 else None
        evaluation.max_score = form.max_score.data
        evaluation.due_date = form.due_date.data
        evaluation.weight_in_course = form.weight_in_course.data
        try:
            db.session.commit()
            flash(_('Evaluation "%(name)s" updated successfully.', name=evaluation.name), 'success')
            return redirect(url_for('admin.edit_new_course', course_id=course.id))
        except Exception as e:
            db.session.rollback()
            flash(_('Error updating evaluation: %(error)s', error=str(e)), 'danger')
            current_app.logger.error(f"Error updating course evaluation {eval_id}: {e}", exc_info=True)
            form = populate_course_evaluation_form_choices(form, course.school_id)
    return render_template('admin/course_evaluation_form.html', title=_('Edit Course Evaluation'), form=form, course=course, evaluation=evaluation, current_app=current_app)

@bp.route('/new-courses/<int:course_id>/evaluations/<int:eval_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_course_evaluation(course_id, eval_id):
    course = NewCourse.query.get_or_404(course_id)
    evaluation = CourseEvaluation.query.filter_by(id=eval_id, course_id=course.id).first_or_404()
    eval_name = evaluation.name
    try:
        db.session.delete(evaluation)
        db.session.commit()
        flash(_('Evaluation "%(name)s" from course "%(course_name)s" deleted successfully.', name=eval_name, course_name=course.name), 'success')
    except Exception as e:
        db.session.rollback()
        flash(_('Error deleting evaluation: %(error)s. It might have student grades associated.', error=str(e)), 'danger')
        current_app.logger.error(f"Error deleting course evaluation {eval_id}: {e}", exc_info=True)
    return redirect(url_for('admin.edit_new_course', course_id=course.id))

@bp.route('/new-courses/<int:course_id>/evaluations/<int:eval_id>/gradebook', methods=['GET', 'POST'])
@login_required
@admin_required
def manage_grades_for_evaluation(course_id, eval_id):
    course = NewCourse.query.get_or_404(course_id)
    evaluation = CourseEvaluation.query.filter_by(id=eval_id, course_id=course.id).first_or_404()
    enrollments = CourseEnrollment.query.filter_by(course_id=course.id, status='enrolled') \
                                    .join(Person).options(db.joinedload(CourseEnrollment.student_person)) \
                                    .order_by(Person.last_name, Person.first_name).all()
    form = GradeBookForm()
    if request.method == 'POST':
        if form.validate_on_submit():
            try:
                for grade_entry_data in form.grades.data:
                    enrollment_id = grade_entry_data['course_enrollment_id']
                    student_grade = StudentGrade.query.filter_by(
                        course_enrollment_id=enrollment_id,
                        course_evaluation_id=evaluation.id
                    ).first()
                    if not student_grade:
                        if (grade_entry_data.get('grade_scale_level_id') is None or int(grade_entry_data.get('grade_scale_level_id')) == 0) and \
                           not grade_entry_data.get('numeric_score') and \
                           not grade_entry_data.get('text_grade', '').strip():
                            continue
                        student_grade = StudentGrade(
                            course_enrollment_id=enrollment_id,
                            course_evaluation_id=evaluation.id
                        )
                        db.session.add(student_grade)
                    student_grade.grade_scale_level_id = grade_entry_data.get('grade_scale_level_id') \
                        if grade_entry_data.get('grade_scale_level_id') and int(grade_entry_data.get('grade_scale_level_id')) > 0 else None
                    student_grade.numeric_score = grade_entry_data.get('numeric_score')
                    student_grade.text_grade = grade_entry_data.get('text_grade', '').strip() if grade_entry_data.get('text_grade') else None
                    student_grade.comments = grade_entry_data.get('comments', '').strip() if grade_entry_data.get('comments') else None
                    student_grade.graded_by_person_id = current_user.person_id
                    student_grade.grading_date = datetime.utcnow()
                db.session.commit()
                flash(_('Grades for "%(eval_name)s" saved successfully.', eval_name=evaluation.name), 'success')
            except Exception as e:
                db.session.rollback()
                flash(_('Error saving grades: %(error)s', error=str(e)), 'danger')
                current_app.logger.error(f"Error saving grades for eval {eval_id}: {e}", exc_info=True)
        else:
            flash(_('There were errors in the form. Please check the grades.'), 'danger')
    while len(form.grades.entries) > 0:
        form.grades.pop_entry()
    grade_scale_levels_choices = []
    if evaluation.grade_scale_id:
        grade_scale = GradeScale.query.get(evaluation.grade_scale_id)
        if grade_scale:
            grade_scale_levels_choices = [(0, _('-- Select Level --'))]
            for level in grade_scale.grade_scale_levels.order_by(GradeScaleLevel.numeric_value.desc(), GradeScaleLevel.min_score_inclusive.desc(), GradeScaleLevel.label).all():
                choice_label = level.label
                grade_scale_levels_choices.append((level.id, choice_label))
            grade_scale_levels_for_js = grade_scale.grade_scale_levels.order_by(GradeScaleLevel.numeric_value.desc(), GradeScaleLevel.min_score_inclusive.desc(), GradeScaleLevel.label).all()
        else:
            grade_scale_levels_choices = [(0, _('-- Scale Error --'))]
            grade_scale_levels_for_js = []
    else:
        grade_scale_levels_choices = [(0, _('-- No Scale Defined --'))]
        grade_scale_levels_for_js = []
    for enrollment in enrollments:
        student_grade = StudentGrade.query.filter_by(
            course_enrollment_id=enrollment.id,
            course_evaluation_id=evaluation.id
        ).first()
        entry_form = StudentGradeEntryForm()
        entry_form.course_enrollment_id.data = enrollment.id
        if student_grade:
            entry_form.grade_scale_level_id.data = student_grade.grade_scale_level_id if student_grade.grade_scale_level_id else 0
            entry_form.numeric_score.data = student_grade.numeric_score
            entry_form.text_grade.data = student_grade.text_grade
            entry_form.comments.data = student_grade.comments
        else:
            entry_form.grade_scale_level_id.data = 0
        entry_form.grade_scale_level_id.choices = grade_scale_levels_choices
        form.grades.append_entry(entry_form)
    return render_template('admin/gradebook_form.html',
                           title=_('Gradebook for %(eval_name)s', eval_name=evaluation.name),
                           form=form, course=course, evaluation=evaluation, enrollments=enrollments,
                           grade_scale_levels_json= [level.to_dict() for level in grade_scale_levels_for_js] if grade_scale_levels_for_js else [],
                           evaluation_scale_type=evaluation.grade_scale.scale_type if evaluation.grade_scale else None,
                           current_app=current_app)

from .forms import CourseSectionForm # Corrected import

def populate_course_section_form_choices(form, school_id):
    teacher_query = Person.query.join(SchoolMembership).filter(
        SchoolMembership.school_id == school_id,
        SchoolMembership.role == 'teacher',
        SchoolMembership.status == 'active'
    )
    form.teacher_person_id.choices = [(0, _('-- Select Teacher (Optional) --'))] + \
                                     [(p.id, f"{p.first_name} {p.last_name or ''}")
                                      for p in teacher_query.order_by(Person.last_name, Person.first_name).all()]
    return form

@bp.route('/new-courses/<int:course_id>/sections/add', methods=['GET', 'POST'])
@login_required
@admin_required
def add_course_section(course_id):
    course = NewCourse.query.get_or_404(course_id)
    form = CourseSectionForm()
    form = populate_course_section_form_choices(form, course.school_id)
    if form.validate_on_submit():
        section = CourseSection(
            course_id=course.id,
            school_id=course.school_id,
            academic_period_id=course.academic_period_id,
            section_identifier=form.section_identifier.data,
            teacher_person_id=form.teacher_person_id.data if form.teacher_person_id.data and form.teacher_person_id.data > 0 else None,
            max_capacity=form.max_capacity.data,
            meeting_days=form.meeting_days.data,
            start_time=form.start_time.data,
            end_time=form.end_time.data,
            location=form.location.data,
            status=form.status.data
        )
        try:
            db.session.add(section)
            db.session.commit()
            flash(_('Section "%(name)s" for course "%(course_name)s" added successfully.', name=section.section_identifier, course_name=course.name), 'success')
            return redirect(url_for('admin.edit_new_course', course_id=course.id))
        except Exception as e:
            db.session.rollback()
            flash(_('Error adding section: %(error)s', error=str(e)), 'danger')
            current_app.logger.error(f"Error adding section for course {course_id}: {e}", exc_info=True)
            form = populate_course_section_form_choices(form, course.school_id)
    return render_template('admin/course_section_form.html', title=_('Add Section to Course'), form=form, course=course, current_app=current_app)

@bp.route('/new-courses/<int:course_id>/sections/<int:section_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_course_section(course_id, section_id):
    course = NewCourse.query.get_or_404(course_id)
    section = CourseSection.query.filter_by(id=section_id, course_id=course.id).first_or_404()
    form = CourseSectionForm(obj=section)
    form = populate_course_section_form_choices(form, course.school_id)
    if request.method == 'GET':
        form.teacher_person_id.data = section.teacher_person_id if section.teacher_person_id else 0
    if form.validate_on_submit():
        section.section_identifier = form.section_identifier.data
        section.teacher_person_id = form.teacher_person_id.data if form.teacher_person_id.data and form.teacher_person_id.data > 0 else None
        section.max_capacity = form.max_capacity.data
        section.meeting_days = form.meeting_days.data
        section.start_time = form.start_time.data
        section.end_time = form.end_time.data
        section.location = form.location.data
        section.status = form.status.data
        try:
            db.session.commit()
            flash(_('Section "%(name)s" updated successfully.', name=section.section_identifier), 'success')
            return redirect(url_for('admin.edit_new_course', course_id=course.id))
        except Exception as e:
            db.session.rollback()
            flash(_('Error updating section: %(error)s', error=str(e)), 'danger')
            current_app.logger.error(f"Error updating section {section_id}: {e}", exc_info=True)
            form = populate_course_section_form_choices(form, course.school_id)
    return render_template('admin/course_section_form.html', title=_('Edit Course Section'), form=form, course=course, section=section, current_app=current_app)

@bp.route('/new-courses/<int:course_id>/sections/<int:section_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_course_section(course_id, section_id):
    course = NewCourse.query.get_or_404(course_id)
    section = CourseSection.query.filter_by(id=section_id, course_id=course.id).first_or_404()
    section_identifier = section.section_identifier
    try:
        db.session.delete(section)
        db.session.commit()
        flash(_('Section "%(name)s" from course "%(course_name)s" deleted successfully.', name=section_identifier, course_name=course.name), 'success')
    except Exception as e:
        db.session.rollback()
        flash(_('Error deleting section: %(error)s. It might have enrollments or attendance records associated.', error=str(e)), 'danger')
        current_app.logger.error(f"Error deleting section {section_id}: {e}", exc_info=True)
    return redirect(url_for('admin.edit_new_course', course_id=course.id))

from ..models import Attendance
# Corrected imports for forms related to Attendance and StudentReportSelectionForm
from .forms import SelectAttendanceCriteriaForm, BulkAttendanceForm, StudentAttendanceEntryForm
from .forms import StudentReportSelectionForm

@bp.route('/reports/student-performance', methods=['GET', 'POST'])
@login_required
@admin_required
def student_performance_report():
    form = StudentReportSelectionForm()
    active_students = Person.query \
        .join(SchoolMembership, Person.id == SchoolMembership.person_id) \
        .filter(SchoolMembership.role == 'student', SchoolMembership.status == 'active') \
        .order_by(Person.last_name, Person.first_name).all()
    form.student_person_id.choices = [(p.id, f"{p.last_name}, {p.first_name} (ID: {p.id})") for p in active_students]
    all_periods = AcademicPeriod.query \
        .join(School, AcademicPeriod.school_id == School.id) \
        .order_by(School.name, AcademicPeriod.start_date.desc()).all()
    form.academic_period_id.choices = [(0, _('-- All Periods --'))] + \
                                      [(ap.id, f"{ap.name} ({ap.school.name})") for ap in all_periods]
    report_data = None
    student = None
    selected_academic_period = None
    if form.validate_on_submit():
        student_id = form.student_person_id.data
        academic_period_id = form.academic_period_id.data if form.academic_period_id.data and form.academic_period_id.data > 0 else None
        student = Person.query.get_or_404(student_id)
        if academic_period_id:
            selected_academic_period = AcademicPeriod.query.get_or_404(academic_period_id)
        query = CourseEnrollment.query.filter_by(student_person_id=student.id) \
            .join(NewCourse, CourseEnrollment.course_id == NewCourse.id) \
            .outerjoin(CourseSection, CourseEnrollment.course_section_id == CourseSection.id) \
            .options(
                db.joinedload(CourseEnrollment.course).joinedload(NewCourse.subject),
                db.joinedload(CourseEnrollment.course).joinedload(NewCourse.academic_period),
                db.joinedload(CourseEnrollment.course_section)
                # CourseEnrollment.grades will be loaded lazily or per its relationship definition.
                # Attributes of StudentGrade (like course_evaluation) will be handled when grades are accessed.
            )
        if selected_academic_period:
            query = query.filter(NewCourse.academic_period_id == selected_academic_period.id)
        enrollments_data = query.order_by(NewCourse.name).all()
        processed_enrollments = []
        for enr in enrollments_data:
            grades_details = []
            for sg in enr.grades:
                grades_details.append({
                    "evaluation_name": sg.course_evaluation.name,
                    "evaluation_type": sg.course_evaluation.evaluation_type.name,
                    "score": sg.numeric_score if sg.numeric_score is not None else sg.text_grade or "-",
                    "max_score": sg.course_evaluation.max_score,
                    "weight": sg.course_evaluation.weight_in_course,
                })
            processed_enrollments.append({
                "course_name": enr.course.name,
                "subject_name": enr.course.subject.name,
                "academic_period_name_course": enr.course.academic_period.name,
                "section_identifier": enr.course_section.section_identifier if enr.course_section else _('N/A'),
                "final_grade_display": enr.current_grade_display or enr.final_grade or "-",
                "status_display": enr.status.replace('_', ' ').title(),
                "grades": grades_details,
                "enrollment_date": enr.enrollment_date.strftime('%Y-%m-%d') if enr.enrollment_date else ""
            })
        report_data = {
            "student_name": f"{student.first_name} {student.last_name}",
            "student_id": student.id,
            "academic_period_name_filter": selected_academic_period.name if selected_academic_period else _("All Periods"),
            "enrollments": processed_enrollments
        }
    elif request.method == 'GET' and request.args.get('student_person_id'):
        student_id = request.args.get('student_person_id', type=int)
        academic_period_id = request.args.get('academic_period_id', type=int)
        if student_id:
            student = Person.query.get_or_404(student_id)
            form.student_person_id.data = student_id
            if academic_period_id and academic_period_id > 0:
                selected_academic_period = AcademicPeriod.query.get_or_404(academic_period_id)
                form.academic_period_id.data = academic_period_id
            query = CourseEnrollment.query.filter_by(student_person_id=student.id) \
                .join(NewCourse, CourseEnrollment.course_id == NewCourse.id) \
                .outerjoin(CourseSection, CourseEnrollment.course_section_id == CourseSection.id) \
                .options(
                    db.joinedload(CourseEnrollment.course).joinedload(NewCourse.subject),
                    db.joinedload(CourseEnrollment.course).joinedload(NewCourse.academic_period),
                    db.joinedload(CourseEnrollment.course_section)
                    # CourseEnrollment.grades will be loaded lazily or per its relationship definition.
                )
            if selected_academic_period:
                query = query.filter(NewCourse.academic_period_id == selected_academic_period.id)
            enrollments_data = query.order_by(NewCourse.name).all()
            processed_enrollments = []
            for enr in enrollments_data:
                grades_details = []
                for sg in enr.grades:
                    grades_details.append({
                        "evaluation_name": sg.course_evaluation.name,
                        "evaluation_type": sg.course_evaluation.evaluation_type.name,
                        "score": sg.numeric_score if sg.numeric_score is not None else sg.text_grade or "-",
                        "max_score": sg.course_evaluation.max_score,
                        "weight": sg.course_evaluation.weight_in_course,
                    })
                processed_enrollments.append({
                    "course_name": enr.course.name,
                    "subject_name": enr.course.subject.name,
                    "academic_period_name_course": enr.course.academic_period.name,
                    "section_identifier": enr.course_section.section_identifier if enr.course_section else _('N/A'),
                    "final_grade_display": enr.current_grade_display or enr.final_grade or "-",
                    "status_display": enr.status.replace('_', ' ').title(),
                    "grades": grades_details,
                    "enrollment_date": enr.enrollment_date.strftime('%Y-%m-%d') if enr.enrollment_date else ""
                })
            report_data = {
                "student_name": f"{student.first_name} {student.last_name}",
                "student_id": student.id,
                "academic_period_name_filter": selected_academic_period.name if selected_academic_period else _("All Periods"),
                "enrollments": processed_enrollments
            }
    return render_template('admin/reports/student_performance_report.html',
                           title=_('Student Academic Performance Report'),
                           form=form,
                           report_data=report_data,
                           student=student,
                           selected_academic_period=selected_academic_period,
                           current_app=current_app)

import io
import csv
from flask import make_response

@bp.route('/reports/student-performance/export/csv')
@login_required
@admin_required
def export_student_performance_csv():
    student_id = request.args.get('student_person_id', type=int)
    academic_period_id = request.args.get('academic_period_id', type=int, default=None)
    if not student_id:
        flash(_("Student ID is required for export."), "danger")
        return redirect(url_for('admin.student_performance_report'))
    student = Person.query.get_or_404(student_id)
    selected_academic_period = None
    if academic_period_id and academic_period_id > 0:
        selected_academic_period = AcademicPeriod.query.get_or_404(academic_period_id)
    query = CourseEnrollment.query.filter_by(student_person_id=student.id) \
        .join(NewCourse, CourseEnrollment.course_id == NewCourse.id) \
        .outerjoin(CourseSection, CourseEnrollment.course_section_id == CourseSection.id) \
        .options(
            db.joinedload(CourseEnrollment.course).joinedload(NewCourse.subject),
            db.joinedload(CourseEnrollment.course).joinedload(NewCourse.academic_period),
            db.joinedload(CourseEnrollment.course_section)
            # CourseEnrollment.grades will be loaded lazily or per its relationship definition.
        )
    if selected_academic_period:
        query = query.filter(NewCourse.academic_period_id == selected_academic_period.id)
    enrollments_data = query.order_by(NewCourse.name).all()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        _('Student Name'), _('Student ID'),
        _('Course Name'), _('Subject'), _('Course Academic Period'), _('Section'),
        _('Enrollment Date'), _('Enrollment Status'), _('Final Grade'),
        _('Evaluation Item'), _('Evaluation Type'), _('Score'), _('Max Score'), _('Weight (%)')
    ])
    student_name_id = f"{student.first_name} {student.last_name} (ID: {student.id})"
    if not enrollments_data:
        writer.writerow([student_name_id, _("N/A"), _("No enrollment data found for the selected criteria."), "", "", "", "", "", "", "", "", "", "", ""])
    else:
        for enr in enrollments_data:
            base_row = [
                f"{student.first_name} {student.last_name}", student.id,
                enr.course.name, enr.course.subject.name, enr.course.academic_period.name,
                enr.course_section.section_identifier if enr.course_section else _('N/A'),
                enr.enrollment_date.strftime('%Y-%m-%d') if enr.enrollment_date else "",
                enr.status.replace('_', ' ').title(),
                enr.current_grade_display or enr.final_grade or "-",
            ]
            if enr.grades:
                for sg in enr.grades:
                    writer.writerow(base_row + [
                        sg.course_evaluation.name,
                        sg.course_evaluation.evaluation_type.name,
                        f"{int(sg.numeric_score)}" if sg.numeric_score is not None and sg.numeric_score == int(sg.numeric_score) else (str(sg.numeric_score) if sg.numeric_score is not None else (sg.text_grade or "-")),
                        f"{int(sg.course_evaluation.max_score)}" if sg.course_evaluation.max_score is not None and sg.course_evaluation.max_score == int(sg.course_evaluation.max_score) else (str(sg.course_evaluation.max_score) if sg.course_evaluation.max_score is not None else '-'),
                        f"{sg.course_evaluation.weight_in_course*100:.0f}%" if sg.course_evaluation.weight_in_course is not None else '-'
                    ])
            else:
                writer.writerow(base_row + [_('No detailed grades'), "", "", "", ""])
    output.seek(0)
    period_name_part = f"_period_{selected_academic_period.id}" if selected_academic_period else "_all_periods"
    filename = f"student_{student.id}_performance{period_name_part}_{datetime.utcnow().strftime('%Y%m%d%H%M%S')}.csv"
    response = make_response(output.getvalue())
    response.headers["Content-Disposition"] = f"attachment; filename={filename}"
    response.headers["Content-type"] = "text/csv"
    return response

from pakmo.reporting.pdf_generators import generate_student_academic_performance_pdf

@bp.route('/reports/student-performance/export/pdf')
@login_required
@admin_required
def export_student_performance_pdf():
    student_id = request.args.get('student_person_id', type=int)
    academic_period_id = request.args.get('academic_period_id', type=int, default=None)
    if not student_id:
        flash(_("Student ID is required for PDF export."), "danger")
        return redirect(url_for('admin.student_performance_report'))
    student = Person.query.get_or_404(student_id)
    selected_academic_period = None
    if academic_period_id and academic_period_id > 0:
        selected_academic_period = AcademicPeriod.query.get_or_404(academic_period_id)
    query = CourseEnrollment.query.filter_by(student_person_id=student.id) \
        .join(NewCourse, CourseEnrollment.course_id == NewCourse.id) \
        .outerjoin(CourseSection, CourseEnrollment.course_section_id == CourseSection.id) \
        .options(
            db.joinedload(CourseEnrollment.course).joinedload(NewCourse.subject),
            db.joinedload(CourseEnrollment.course).joinedload(NewCourse.academic_period),
            db.joinedload(CourseEnrollment.course_section)
            # CourseEnrollment.grades will be loaded lazily or per its relationship definition.
        )
    if selected_academic_period:
        query = query.filter(NewCourse.academic_period_id == selected_academic_period.id)
    enrollments_data = query.order_by(NewCourse.name).all()
    processed_enrollments = []
    for enr in enrollments_data:
        grades_details = []
        for sg in enr.grades:
            grades_details.append({
                "evaluation_name": sg.course_evaluation.name,
                "evaluation_type": sg.course_evaluation.evaluation_type.name,
                "score": sg.numeric_score if sg.numeric_score is not None else sg.text_grade or "-",
                "max_score": sg.course_evaluation.max_score,
                "weight": sg.course_evaluation.weight_in_course,
            })
        processed_enrollments.append({
            "course_name": enr.course.name,
            "subject_name": enr.course.subject.name,
            "academic_period_name_course": enr.course.academic_period.name,
            "section_identifier": enr.course_section.section_identifier if enr.course_section else _('N/A'),
            "final_grade_display": enr.current_grade_display or enr.final_grade or "-",
            "status_display": enr.status.replace('_', ' ').title(),
            "grades": grades_details,
            "enrollment_date": enr.enrollment_date.strftime('%Y-%m-%d') if enr.enrollment_date else ""
        })
    if not processed_enrollments:
         flash(_("No data to generate PDF report."), "warning")
         return redirect(url_for('admin.student_performance_report', student_person_id=student_id, academic_period_id=academic_period_id))
    try:
        pdf_buffer = generate_student_academic_performance_pdf(student, processed_enrollments, selected_academic_period)
        period_name_part = f"_period_{selected_academic_period.id}" if selected_academic_period else "_all_periods"
        filename = f"student_{student.id}_performance_report{period_name_part}_{datetime.utcnow().strftime('%Y%m%d%H%M%S')}.pdf"
        response = make_response(pdf_buffer.getvalue())
        response.headers['Content-Type'] = 'application/pdf'
        response.headers['Content-Disposition'] = f'attachment; filename={filename}'
        return response
    except Exception as e:
        current_app.logger.error(f"Error generating PDF for student {student_id}: {e}", exc_info=True)
        flash(_("Error generating PDF report. Please check logs."), "danger")
        return redirect(url_for('admin.student_performance_report', student_person_id=student_id, academic_period_id=academic_period_id))

# --- Attendance Management (Phase 7) ---
from ..models import Attendance # CourseSection is already imported
# SelectAttendanceCriteriaForm, BulkAttendanceForm, StudentAttendanceEntryForm already imported correctly above or at top

# --- Course Performance Report (Phase 7 - Detailed Reporting) ---
from .forms import CoursePerformanceSelectionForm # Corrected import
from pakmo.reporting.pdf_generators import generate_course_performance_pdf # Already imported Student Perf PDF

@bp.route('/reports/course-performance', methods=['GET', 'POST'])
@login_required
@admin_required
def course_performance_report():
    form = CoursePerformanceSelectionForm()

    all_courses = NewCourse.query.join(School).order_by(School.name, NewCourse.name).all()
    form.course_id.choices = [(c.id, f"{c.name} ({c.school.name})") for c in all_courses]

    all_periods = AcademicPeriod.query.join(School).order_by(School.name, AcademicPeriod.start_date.desc()).all()
    form.academic_period_id.choices = [(0, _('-- All Relevant Periods --'))] + \
                                      [(ap.id, f"{ap.name} ({ap.school.name})") for ap in all_periods]

    form.course_section_id.choices = [(0, _('-- All Sections for Course --'))]
    # Dynamically populate sections if a course is selected (either from POST or GET args)
    course_id_for_sections = None
    if form.course_id.data : # If form has been submitted or pre-filled by GET
        course_id_for_sections = form.course_id.data
    elif request.args.get('course_id'):
        course_id_for_sections = request.args.get('course_id', type=int)

    if course_id_for_sections:
        sections_for_course = CourseSection.query.filter_by(course_id=course_id_for_sections).order_by(CourseSection.section_identifier).all()
        form.course_section_id.choices.extend([(s.id, s.section_identifier) for s in sections_for_course])


    report_data = None
    selected_course = None
    selected_academic_period_filter = None # Renamed to avoid clash with course's own period
    selected_section_filter = None # Renamed

    process_report = form.is_submitted() and form.submit.data

    if process_report and form.validate():
        course_id = form.course_id.data
        academic_period_id = form.academic_period_id.data if form.academic_period_id.data and form.academic_period_id.data > 0 else None
        section_id = form.course_section_id.data if form.course_section_id.data and form.course_section_id.data > 0 else None

        selected_course = NewCourse.query.get_or_404(course_id)
        effective_academic_period_name = _("All Relevant Periods")

        # Determine the actual academic period to filter by
        actual_filter_period_id = None
        if academic_period_id:
            selected_academic_period_filter = AcademicPeriod.query.get_or_404(academic_period_id)
            effective_academic_period_name = selected_academic_period_filter.name
            actual_filter_period_id = selected_academic_period_filter.id
        elif selected_course.academic_period:
            # If no period filter, but course has a period, use course's period for context
            # This means we are reporting on the course's specific offering in its defined period
            selected_academic_period_filter = selected_course.academic_period
            effective_academic_period_name = selected_course.academic_period.name
            actual_filter_period_id = selected_course.academic_period_id

        if section_id:
            selected_section_filter = CourseSection.query.filter_by(id=section_id, course_id=course_id).first_or_404()

        enrollments_query = CourseEnrollment.query.join(NewCourse, NewCourse.id == CourseEnrollment.course_id).filter(NewCourse.id == selected_course.id)

        if actual_filter_period_id:
            enrollments_query = enrollments_query.filter(NewCourse.academic_period_id == actual_filter_period_id)

        if selected_section_filter:
            enrollments_query = enrollments_query.filter(CourseEnrollment.course_section_id == selected_section_filter.id)

        enrollments = enrollments_query.options(
            # Let CourseEnrollment.grades load lazily or per its relationship definition.
            # StudentGrade attributes will be handled when grades are accessed.
            db.joinedload(CourseEnrollment.student_person) # Eager load student details if needed elsewhere
        ).all()

        total_enrollments = len(enrollments)
        valid_final_grades_numeric = []
        grade_distribution_counts = {}
        passing_students_count = 0
        students_with_any_grade_info = 0

        for enr in enrollments:
            numeric_grade_for_avg, grade_label_for_dist, is_passing = None, "N/A", None
            if enr.final_grade: # Check if final_grade is already set (e.g. manually entered)
                try:
                    numeric_grade_for_avg = float(enr.final_grade)
                    grade_label_for_dist = enr.final_grade # Use it as label if numeric
                except ValueError: # final_grade is text
                    grade_label_for_dist = enr.final_grade
                    # Try to map text final_grade to a numeric value and passing status if a grade scale is used for final grades
                    # This requires a defined GradeScale for the course's final grades, not individual evaluations.
                    # For now, we'll primarily rely on StudentGrade.grade_scale_level for pass/fail.

            # Determine pass/fail and distribution label from StudentGrade records if available
            # This uses the grade_scale_level attached to individual student_grades.
            # Assumes the "final determining grade" for pass/fail comes from one of these.
            final_determining_sg = None
            if enr.grades:
                students_with_any_grade_info +=1 # Has at least one grade item
                for sg in sorted(enr.grades, key=lambda g: g.grading_date or datetime.min, reverse=True):
                    if sg.grade_scale_level:
                        final_determining_sg = sg
                        break
                if not final_determining_sg and enr.grades: # Fallback if no specific scale level
                    final_determining_sg = enr.grades[0] # Take the first one if no scale level found on any

            if final_determining_sg and final_determining_sg.grade_scale_level:
                grade_label_for_dist = final_determining_sg.grade_scale_level.label
                is_passing = final_determining_sg.grade_scale_level.is_passing_grade
                if numeric_grade_for_avg is None: # If not set by enr.final_grade
                    if final_determining_sg.grade_scale_level.numeric_value is not None:
                        numeric_grade_for_avg = final_determining_sg.grade_scale_level.numeric_value
                    elif final_determining_sg.numeric_score is not None:
                        numeric_grade_for_avg = final_determining_sg.numeric_score

            if numeric_grade_for_avg is not None:
                 valid_final_grades_numeric.append(numeric_grade_for_avg)

            if is_passing:
                passing_students_count +=1

            grade_distribution_counts[grade_label_for_dist] = grade_distribution_counts.get(grade_label_for_dist, 0) + 1

        avg_final_grade_value = sum(valid_final_grades_numeric) / len(valid_final_grades_numeric) if valid_final_grades_numeric else None
        pass_rate_value = (passing_students_count / students_with_any_grade_info * 100) if students_with_any_grade_info > 0 else None
        failure_rate_value = 100.0 - pass_rate_value if pass_rate_value is not None and students_with_any_grade_info > 0 else None

        grade_distribution_list = []
        # Use students_with_any_grade_info for percentage if it's a better representation of graded students
        # Or total_enrollments if we want percentage of all enrolled. Let's use total_enrollments for now.
        denominator_for_dist_percent = total_enrollments if total_enrollments > 0 else 1
        for label, count in sorted(grade_distribution_counts.items()):
            grade_distribution_list.append({
                "label": label,
                "count": count,
                "percentage": (count / denominator_for_dist_percent) * 100
            })

        report_data = {
            "course_name": selected_course.name,
            "academic_period_name_effective": effective_academic_period_name,
            "section_name": selected_section_filter.section_identifier if selected_section_filter else _("All Sections"),
            "metrics": {
                "total_enrollments": total_enrollments,
                "average_final_grade": avg_final_grade_value,
                "pass_rate": pass_rate_value,
                "failure_rate": failure_rate_value,
                "grade_distribution": grade_distribution_list,
                "students_with_grade_info": students_with_any_grade_info
            }
        }

    elif request.method == 'GET' and request.args.get('course_id'):
        course_id_get = request.args.get('course_id', type=int)
        academic_period_id_get = request.args.get('academic_period_id', type=int)
        section_id_get = request.args.get('section_id', type=int)

        if course_id_get:
            selected_course = NewCourse.query.get_or_404(course_id_get)
            form.course_id.data = course_id_get

            # Sections are already populated based on course_id_for_sections logic above.
            # We need to set the selected value if it's in args.
            if academic_period_id_get and academic_period_id_get > 0:
                selected_academic_period_filter = AcademicPeriod.query.get_or_404(academic_period_id_get)
                form.academic_period_id.data = academic_period_id_get
            if section_id_get and section_id_get > 0:
                selected_section_obj = CourseSection.query.filter_by(id=section_id_get, course_id=course_id_get).first()
                if selected_section_obj:
                    selected_section_filter = selected_section_obj
                    form.course_section_id.data = section_id_get
                else:
                    form.course_section_id.data = 0

    return render_template('admin/reports/course_performance_report.html',
                           title=_('Course Performance Analysis'),
                           form=form,
                           report_data=report_data,
                           selected_course=selected_course,
                           selected_academic_period=selected_academic_period_filter, # Use the correct variable
                           selected_section=selected_section_filter, # Use the correct variable
                           current_app=current_app)

@bp.route('/reports/course-performance/export/csv')
@login_required
@admin_required
def export_course_performance_csv():
    course_id = request.args.get('course_id', type=int)
    academic_period_id = request.args.get('academic_period_id', type=int, default=None)
    section_id = request.args.get('section_id', type=int, default=None)

    if not course_id:
        flash(_("Course ID is required for export."), "danger")
        return redirect(url_for('admin.course_performance_report'))

    selected_course = NewCourse.query.get_or_404(course_id)
    selected_academic_period = None
    selected_section = None

    effective_academic_period_name = _("All Relevant Periods")
    actual_filter_period_id = None
    if academic_period_id and academic_period_id > 0:
        selected_academic_period = AcademicPeriod.query.get_or_404(academic_period_id)
        effective_academic_period_name = selected_academic_period.name
        actual_filter_period_id = selected_academic_period.id
    elif selected_course.academic_period:
        selected_academic_period = selected_course.academic_period
        effective_academic_period_name = selected_course.academic_period.name
        actual_filter_period_id = selected_course.academic_period.id

    if section_id and section_id > 0:
        selected_section = CourseSection.query.filter_by(id=section_id, course_id=course_id).first_or_404()

    enrollments_query = CourseEnrollment.query.join(NewCourse).filter(NewCourse.id == selected_course.id)
    if actual_filter_period_id:
        enrollments_query = enrollments_query.filter(NewCourse.academic_period_id == actual_filter_period_id)
    if selected_section:
        enrollments_query = enrollments_query.filter(CourseEnrollment.course_section_id == selected_section.id)

    enrollments = enrollments_query.options(
        # Let CourseEnrollment.grades load lazily or per its relationship definition.
        db.joinedload(CourseEnrollment.student_person)
    ).all()

    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow([_('Course Name'), selected_course.name])
    writer.writerow([_('Academic Period'), effective_academic_period_name])
    writer.writerow([_('Section'), selected_section.section_identifier if selected_section else _("All Sections")])
    writer.writerow([])

    total_enrollments_csv = len(enrollments)
    valid_final_grades_numeric_csv = []
    grade_counts_csv = {}
    passing_students_count_csv = 0
    students_with_any_grade_info_csv = 0

    for enr_csv in enrollments: # Renamed to avoid clash
        numeric_grade_for_avg_csv, grade_label_for_dist_csv, is_passing_csv = None, "N/A", None
        if enr_csv.final_grade:
            try: numeric_grade_for_avg_csv = float(enr_csv.final_grade)
            except ValueError: pass
        final_determining_sg_csv = None
        if enr_csv.grades:
            students_with_any_grade_info_csv +=1
            for sg_csv in sorted(enr_csv.grades, key=lambda g: g.grading_date or datetime.min, reverse=True):
                if sg_csv.grade_scale_level: final_determining_sg_csv = sg_csv; break
            if not final_determining_sg_csv and enr_csv.grades: final_determining_sg_csv = enr_csv.grades[0]
        if final_determining_sg_csv and final_determining_sg_csv.grade_scale_level:
            grade_label_for_dist_csv = final_determining_sg_csv.grade_scale_level.label
            is_passing_csv = final_determining_sg_csv.grade_scale_level.is_passing_grade
            if numeric_grade_for_avg_csv is None:
                if final_determining_sg_csv.grade_scale_level.numeric_value is not None:
                    numeric_grade_for_avg_csv = final_determining_sg_csv.grade_scale_level.numeric_value
                elif final_determining_sg_csv.numeric_score is not None:
                    numeric_grade_for_avg_csv = final_determining_sg_csv.numeric_score
        elif numeric_grade_for_avg_csv is not None: grade_label_for_dist_csv = str(numeric_grade_for_avg_csv)
        elif enr_csv.final_grade: grade_label_for_dist_csv = enr_csv.final_grade
        if numeric_grade_for_avg_csv is not None: valid_final_grades_numeric_csv.append(numeric_grade_for_avg_csv)
        if is_passing_csv: passing_students_count_csv +=1
        grade_counts_csv[grade_label_for_dist_csv] = grade_counts_csv.get(grade_label_for_dist_csv, 0) + 1

    avg_final_grade_value_csv = sum(valid_final_grades_numeric_csv) / len(valid_final_grades_numeric_csv) if valid_final_grades_numeric_csv else None
    pass_rate_value_csv = (passing_students_count_csv / students_with_any_grade_info_csv * 100) if students_with_any_grade_info_csv > 0 else None

    writer.writerow([_('Metric'), _('Value')])
    writer.writerow([_('Total Enrollments'), total_enrollments_csv])
    writer.writerow([_('Average Final Grade'), f"{avg_final_grade_value_csv:.2f}" if avg_final_grade_value_csv is not None else "N/A"])
    writer.writerow([_('Pass Rate'), f"{pass_rate_value_csv:.2f}%" if pass_rate_value_csv is not None else "N/A"])
    writer.writerow([_('Students with Grade Info'), students_with_any_grade_info_csv])
    writer.writerow([])

    writer.writerow([_('Grade Distribution')])
    writer.writerow([_('Grade/Label'), _('Count'), _('Percentage')])
    denominator_for_dist_percent_csv = total_enrollments_csv if total_enrollments_csv > 0 else 1
    if grade_counts_csv:
        for label, count in sorted(grade_counts_csv.items()):
            writer.writerow([label, count, f"{(count / denominator_for_dist_percent_csv) * 100:.2f}%"])
    else:
        writer.writerow([_("No grade distribution data"), "", ""])

    output.seek(0)
    period_name_part = f"_period_{selected_academic_period.id}" if selected_academic_period else "_all_relevant"
    section_name_part = f"_section_{selected_section.id}" if selected_section else "_all_sections"
    filename = f"course_{selected_course.id}_performance{period_name_part}{section_name_part}_{datetime.utcnow().strftime('%Y%m%d%H%M%S')}.csv"
    response = make_response(output.getvalue())
    response.headers["Content-Disposition"] = f"attachment; filename={filename}"
    response.headers["Content-type"] = "text/csv"
    return response

from pakmo.reporting.pdf_generators import generate_course_performance_pdf

@bp.route('/reports/course-performance/export/pdf')
@login_required
@admin_required
def export_course_performance_pdf():
    course_id = request.args.get('course_id', type=int)
    academic_period_id = request.args.get('academic_period_id', type=int, default=None)
    section_id = request.args.get('section_id', type=int, default=None)

    if not course_id:
        flash(_("Course ID is required for PDF export."), "danger")
        return redirect(url_for('admin.course_performance_report'))

    selected_course = NewCourse.query.get_or_404(course_id)
    selected_academic_period = None
    selected_section = None
    effective_academic_period_name = _("All Relevant Periods")
    actual_filter_period_id = None

    if academic_period_id and academic_period_id > 0:
        selected_academic_period = AcademicPeriod.query.get_or_404(academic_period_id)
        effective_academic_period_name = selected_academic_period.name
        actual_filter_period_id = selected_academic_period.id
    elif selected_course.academic_period:
        selected_academic_period = selected_course.academic_period
        effective_academic_period_name = selected_course.academic_period.name
        actual_filter_period_id = selected_course.academic_period.id

    selected_section_identifier = _("All Sections")
    if section_id and section_id > 0:
        selected_section = CourseSection.query.filter_by(id=section_id, course_id=course_id).first_or_404()
        selected_section_identifier = selected_section.section_identifier

    enrollments_query = CourseEnrollment.query.join(NewCourse).filter(NewCourse.id == selected_course.id)
    if actual_filter_period_id:
        enrollments_query = enrollments_query.filter(NewCourse.academic_period_id == actual_filter_period_id)
    if selected_section:
        enrollments_query = enrollments_query.filter(CourseEnrollment.course_section_id == selected_section.id)

    enrollments = enrollments_query.options(
        # Let CourseEnrollment.grades load lazily or per its relationship definition.
        db.joinedload(CourseEnrollment.student_person) # Eager load student details
    ).all()

    total_enrollments = len(enrollments)
    valid_final_grades_numeric = []
    grade_counts = {}
    passing_students_count = 0
    students_with_any_grade_info = 0

    for enr in enrollments: # Renamed to avoid clash
        numeric_grade_for_avg, grade_label_for_dist, is_passing = None, "N/A", None
        if enr.final_grade:
            try: numeric_grade_for_avg = float(enr.final_grade)
            except ValueError: pass
        final_determining_sg = None
        if enr.grades:
            students_with_any_grade_info +=1
            for sg in sorted(enr.grades, key=lambda g: g.grading_date or datetime.min, reverse=True):
                if sg.grade_scale_level: final_determining_sg = sg; break
            if not final_determining_sg and enr.grades: final_determining_sg = enr.grades[0]
        if final_determining_sg and final_determining_sg.grade_scale_level:
            grade_label_for_dist = final_determining_sg.grade_scale_level.label
            is_passing = final_determining_sg.grade_scale_level.is_passing_grade
            if numeric_grade_for_avg is None:
                if final_determining_sg.grade_scale_level.numeric_value is not None:
                    numeric_grade_for_avg = final_determining_sg.grade_scale_level.numeric_value
                elif final_determining_sg.numeric_score is not None:
                    numeric_grade_for_avg = final_determining_sg.numeric_score
        elif numeric_grade_for_avg is not None: grade_label_for_dist = str(numeric_grade_for_avg)
        elif enr.final_grade: grade_label_for_dist = enr.final_grade
        if numeric_grade_for_avg is not None: valid_final_grades_numeric.append(numeric_grade_for_avg)
        if is_passing: passing_students_count +=1
        grade_counts[grade_label_for_dist] = grade_counts.get(grade_label_for_dist, 0) + 1

    avg_final_grade_value = sum(valid_final_grades_numeric) / len(valid_final_grades_numeric) if valid_final_grades_numeric else None
    pass_rate_value = (passing_students_count / students_with_any_grade_info * 100) if students_with_any_grade_info > 0 else None
    failure_rate_value = 100.0 - pass_rate_value if pass_rate_value is not None and students_with_any_grade_info > 0 else None

    grade_distribution_list = []
    denominator_for_dist_percent_pdf = total_enrollments if total_enrollments > 0 else 1
    if grade_counts:
        for label, count in sorted(grade_counts.items()):
            grade_distribution_list.append({"label": label, "count": count, "percentage": (count / denominator_for_dist_percent_pdf) * 100})

    report_data_metrics = {
        "total_enrollments": total_enrollments, "average_final_grade": avg_final_grade_value,
        "pass_rate": pass_rate_value, "failure_rate": failure_rate_value,
        "grade_distribution": grade_distribution_list, "students_with_grade_info": students_with_any_grade_info
    }

    if total_enrollments == 0:
         flash(_("No data to generate PDF report for the selected criteria."), "warning")
         return redirect(url_for('admin.course_performance_report', course_id=course_id, academic_period_id=academic_period_id, section_id=section_id))

    try:
        pdf_buffer = generate_course_performance_pdf(selected_course, report_data_metrics, effective_academic_period_name, selected_section_identifier)
        period_name_part = f"_period_{selected_academic_period.id}" if selected_academic_period else "_all_relevant"
        section_name_part = f"_section_{selected_section.id}" if selected_section else "_all_sections"
        filename = f"course_{selected_course.id}_performance_report{period_name_part}{section_name_part}_{datetime.utcnow().strftime('%Y%m%d%H%M%S')}.pdf"
        response = make_response(pdf_buffer.getvalue())
        response.headers['Content-Type'] = 'application/pdf'
        response.headers['Content-Disposition'] = f'attachment; filename={filename}'
        return response
    except Exception as e:
        current_app.logger.error(f"Error generating Course Performance PDF for course {course_id}: {e}", exc_info=True)
        flash(_("Error generating PDF report. Please check logs."), "danger")
        return redirect(url_for('admin.course_performance_report', course_id=course_id, academic_period_id=academic_period_id, section_id=section_id))

@bp.route('/attendance/manage', methods=['GET', 'POST'])
@login_required
@admin_required
def manage_attendance():
    select_form = SelectAttendanceCriteriaForm()
    active_sections = CourseSection.query \
        .join(NewCourse, CourseSection.course_id == NewCourse.id) \
        .join(School, CourseSection.school_id == School.id) \
        .filter(CourseSection.status.in_(['active', 'completed', 'full'])) \
        .order_by(School.name, NewCourse.name, CourseSection.section_identifier).all()
    select_form.course_section_id.choices = [
        (s.id, f"{s.school.name} - {s.course.name} - Section: {s.section_identifier}") for s in active_sections
    ]
    bulk_form = BulkAttendanceForm()
    students_to_display = []
    selected_section_att = None # Renamed to avoid clash
    selected_date_att = None # Renamed

    if 'submit_select' in request.form and select_form.validate_on_submit():
        selected_section_id = select_form.course_section_id.data
        selected_date_att = select_form.attendance_date.data
        selected_section_att = CourseSection.query.get_or_404(selected_section_id)
        enrollments = CourseEnrollment.query \
            .filter_by(course_section_id=selected_section_id, status='enrolled') \
            .join(Person, CourseEnrollment.student_person_id == Person.id) \
            .options(db.joinedload(CourseEnrollment.student_person)) \
            .order_by(Person.last_name, Person.first_name).all()
        bulk_form.course_section_id.data = selected_section_id
        bulk_form.attendance_date.data = selected_date_att.isoformat()
        while len(bulk_form.students_attendance.entries) > 0:
            bulk_form.students_attendance.pop_entry()
        for enrollment in enrollments:
            student_person = enrollment.student_person
            existing_attendance = Attendance.query.filter_by(
                course_section_id=selected_section_id,
                student_person_id=student_person.id,
                attendance_date=selected_date_att
            ).first()
            entry_form_data = {
                'student_person_id': student_person.id,
                'status': existing_attendance.status if existing_attendance else 'present',
                'remarks': existing_attendance.remarks if existing_attendance else ''
            }
            bulk_form.students_attendance.append_entry(data=entry_form_data)
            students_to_display.append(student_person)
    elif 'submit_save' in request.form and bulk_form.validate_on_submit():
        course_section_id_save = bulk_form.course_section_id.data # Renamed
        attendance_date_str_save = bulk_form.attendance_date.data # Renamed
        attendance_date_obj_save = datetime.strptime(attendance_date_str_save, '%Y-%m-%d').date() # Renamed
        try:
            for student_att_data in bulk_form.students_attendance.data:
                student_person_id = student_att_data['student_person_id']
                status = student_att_data['status']
                remarks = student_att_data['remarks']
                attendance_record = Attendance.query.filter_by(
                    course_section_id=course_section_id_save,
                    student_person_id=student_person_id,
                    attendance_date=attendance_date_obj_save
                ).first()
                if attendance_record:
                    attendance_record.status = status
                    attendance_record.remarks = remarks
                    attendance_record.updated_at = datetime.utcnow()
                else:
                    attendance_record = Attendance(
                        course_section_id=course_section_id_save,
                        student_person_id=student_person_id,
                        attendance_date=attendance_date_obj_save,
                        status=status,
                        remarks=remarks
                    )
                    db.session.add(attendance_record)
            db.session.commit()
            flash(_('Attendance for %(date)s saved successfully.', date=attendance_date_obj_save.strftime('%Y-%m-%d')), 'success')
            return redirect(url_for('admin.manage_attendance'))
        except Exception as e:
            db.session.rollback()
            flash(_('Error saving attendance: %(error)s', error=str(e)), 'danger')
            current_app.logger.error(f"Error saving attendance: {e}", exc_info=True)
            selected_section_att = CourseSection.query.get(course_section_id_save) # Use correct var
            enrollments = CourseEnrollment.query \
                .filter_by(course_section_id=course_section_id_save, status='enrolled') \
                .join(Person).options(db.joinedload(CourseEnrollment.student_person)) \
                .order_by(Person.last_name, Person.first_name).all()
            for enrollment in enrollments: students_to_display.append(enrollment.student_person)
            selected_date_att = attendance_date_obj_save # Use correct var
    return render_template('admin/manage_attendance.html',
                           title=_('Manage Attendance'),
                           select_form=select_form,
                           bulk_form=bulk_form,
                           students_to_display=students_to_display,
                           selected_section=selected_section_att, # Use correct var
                           selected_date=selected_date_att, # Use correct var
                           current_app=current_app)
