from flask import render_template, redirect, url_for, flash, request
from flask_login import login_required
import os # For path operations
from werkzeug.utils import secure_filename # For securing filenames
from flask import current_app # To access app.config
from ..auth.decorators import admin_required
from ..models import User, Course, CourseActivity, Enrollment, ActivityCompletion # Import all needed models
from .. import db # Import db for database operations
from . import bp
from flask_babel import _
from ..forms import AddCourseForm, EditCourseForm, UserUpdateForm, CourseProgressImportForm # Changed UserImportForm to UserUpdateForm
from ..tasks import process_user_import_csv, process_course_progress_csv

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

@bp.route('/update_users', methods=['GET', 'POST']) # Renamed route
@login_required
@admin_required
def update_users(): # Renamed function
    form = UserUpdateForm() # Using renamed form
    if form.validate_on_submit():
        file = form.csv_file.data
        filename = secure_filename(file.filename)

        upload_folder = current_app.config.get('UPLOAD_FOLDER', 'instance/uploads') # Default if not set
        if not os.path.exists(upload_folder):
            os.makedirs(upload_folder, exist_ok=True) # Ensure exist_ok=True

        file_path = os.path.join(upload_folder, filename)
        file.save(file_path)

        # Call the function directly instead of using Celery
        result = process_user_import_csv(file_path) # This is now a direct call

        # Provide feedback based on the result
        if result.get("status") == "Completed":
            flash(_('User update from CSV completed: %(message)s', message=result.get("message")), 'success') # Changed text
        elif result.get("status") == "Failed":
            flash(_('User update from CSV failed: %(message)s Details: %(details)s', message=result.get("message"), details=str(result.get("details"))), 'danger') # Changed text
        else:
            flash(_('User update from CSV finished with an unknown status.'), 'warning') # Changed text

        return redirect(url_for('admin.index')) # Redirect to admin dashboard or user list

    return render_template('import_users.html', title=_('Update Users from CSV'), form=form, current_app=current_app) # Changed title, will rename template file later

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
