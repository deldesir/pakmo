from flask import render_template, redirect, url_for, flash, request, jsonify # Added jsonify
from flask_login import login_required
import os # For path operations
from werkzeug.utils import secure_filename # For securing filenames
from flask import current_app # To access app.config
from ..auth.decorators import admin_required
from ..models import User, Course, CourseActivity, Enrollment, ActivityCompletion # Import all needed models
from .. import db # Import db for database operations
from . import bp
from flask_babel import _
from ..forms import AddCourseForm, EditCourseForm, UserUpdateForm, CourseProgressImportForm, EditUserForm # Added EditUserForm
from ..tasks import process_user_import_csv, process_course_progress_csv
from ..models import Department # Required for populating department choices

# Example: Admin dashboard or a simple admin home page
@bp.route('/')
@login_required
@admin_required
def index():
    return render_template('admin_dashboard.html', title=_('Admin Dashboard'), current_app=current_app)

@bp.route('/users')
@login_required
@admin_required
def list_users():
    users = User.query.all()
    return render_template('users.html', title=_('Manage Users'), users=users, current_app=current_app)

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
    user = User.query.get_or_404(user_id)
    form = EditUserForm(original_email=user.email, obj=user) # Pass original_email and pre-populate with user data

    # Populate department choices
    # Adding an option for 'No Department' explicitly if department_id can be None
    form.department_id.choices = [(0, _('No Department'))] + [(d.id, d.name) for d in Department.query.order_by('name').all()]

    if form.validate_on_submit():
        user.first_name = form.first_name.data.strip()
        user.last_name = form.last_name.data.strip() if form.last_name.data else None
        user.email = form.email.data.strip().lower()
        user.phone_number = form.phone_number.data.strip() if form.phone_number.data else None
        user.professional_phone_number = form.professional_phone_number.data.strip() if form.professional_phone_number.data else None

        # Handle department_id: 0 means no department (NULL)
        if form.department_id.data and form.department_id.data > 0:
            user.department_id = form.department_id.data
        else:
            user.department_id = None

        user.role = form.role.data.strip()

        try:
            db.session.commit()
            flash(_('User "%(user_email)s" has been updated successfully.', user_email=user.email), 'success')
            return redirect(url_for('admin.list_users'))
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"Error updating user {user.email}: {e}")
            flash(_('Error updating user: %(error)s', error=str(e)), 'danger')

    # Pre-select department if user already has one for GET request
    # obj=user handles this for most fields, but for SelectField, ensure current value is set if it's None initially
    if request.method == 'GET' and user.department_id is None:
         form.department_id.data = 0 # Default to 'No Department' if user has no department

    return render_template('admin/edit_user.html', title=_('Edit User'), form=form, user=user, current_app=current_app)

@bp.route('/inline_edit_user', methods=['POST'])
@login_required
@admin_required
def inline_edit_user():
    data = request.get_json()
    if not data:
        return jsonify({'status': 'error', 'message': 'Invalid request. No JSON data received.'}), 400

    user_id = data.get('user_id')
    field_name = data.get('field_name')
    new_value = data.get('new_value', '').strip() # Default to empty string and strip

    if not all([user_id, field_name]):
        return jsonify({'status': 'error', 'message': 'Missing user_id or field_name.'}), 400

    user = User.query.get(user_id)
    if not user:
        return jsonify({'status': 'error', 'message': 'User not found.'}), 404

    allowed_fields = ['first_name', 'last_name', 'role', 'phone_number', 'professional_phone_number']
    if field_name not in allowed_fields:
        return jsonify({'status': 'error', 'message': f'Field {field_name} is not allowed for inline editing.'}), 400

    # Basic validation for required fields
    if field_name in ['first_name', 'role'] and not new_value:
        return jsonify({'status': 'error', 'message': f'{field_name.replace("_", " ").capitalize()} cannot be empty.'}), 400

    # For nullable fields, allow empty string to set them to None
    if field_name in ['last_name', 'phone_number', 'professional_phone_number'] and not new_value:
        new_value = None

    try:
        setattr(user, field_name, new_value)
        db.session.commit()
        # Return the processed new value (e.g. None if it was an empty string for a nullable field)
        # For display consistency, it might be better to return the actual attribute value after commit
        processed_value = getattr(user, field_name)
        return jsonify({'status': 'success', 'message': 'User updated successfully.', 'newValue': processed_value if processed_value is not None else ''})
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error during inline edit for user {user_id}, field {field_name}: {e}")
        return jsonify({'status': 'error', 'message': f'An error occurred: {str(e)}'}), 500
