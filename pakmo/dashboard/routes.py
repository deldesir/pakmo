from flask import render_template, current_app
from flask_login import login_required
from . import dashboard_bp
from pakmo.models import User, Enrollment, Course # Ensure all necessary models are imported
from sqlalchemy import func # For database functions like AVG, COUNT
from datetime import datetime, timedelta # For date calculations
from pakmo import db # Import db instance for session

@dashboard_bp.route('/')
@login_required
def index():
    # Calculate Total Active Students: Students with at least one enrollment
    # This is a simple definition of "active". Could be refined (e.g., recent login, recent activity).
    total_active_students = db.session.query(func.count(User.id.distinct())).\
        join(Enrollment, User.id == Enrollment.student_id).\
        filter(User.role.ilike('%Student%')).scalar() or 0

    # Calculate Overall Completion Rate
    # Sum of all progress_percentages / number of enrollments.
    # Enrollment.progress_percentage is a property, so we can't directly average it in SQL.
    # We need to fetch enrollments and calculate average in Python.
    enrollments = Enrollment.query.all()
    if enrollments:
        total_progress = sum(e.progress_percentage for e in enrollments)
        overall_completion_rate = total_progress / len(enrollments)
    else:
        overall_completion_rate = 0.0

    # Calculate New Registrations (Current Month)
    # This requires a 'created_at' or 'registration_date' field in the User model.
    # Assuming User model has `registration_date` or similar. If not, this query will need adjustment
    # or the model needs an update. For now, let's assume no such field exists and set it to 0.
    # If `User.enrollments` relationship exists and `Enrollment` has `enrollment_date`,
    # we could count users whose first enrollment was this month.
    # For now, as `User` model does not have a direct `registration_date`, we'll use a placeholder.
    # A more robust solution would be to add `created_at` to the User model.
    # Let's count users whose *first enrollment date* is in the current month.

    # Get the first day of the current month
    today = datetime.utcnow()
    first_day_of_month = today.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

    # Subquery to find the first enrollment date for each student
    first_enrollment_subquery = db.session.query(
        Enrollment.student_id,
        func.min(Enrollment.enrollment_date).label('first_enrollment_date')
    ).group_by(Enrollment.student_id).subquery()

    # Count students whose first enrollment date is in the current month
    new_registrations_month = db.session.query(func.count(User.id)).\
        join(first_enrollment_subquery, User.id == first_enrollment_subquery.c.student_id).\
        filter(User.role.ilike('%Student%')).\
        filter(first_enrollment_subquery.c.first_enrollment_date >= first_day_of_month).\
        scalar() or 0

    # Alternative for new_registrations_month if User had a creation_date field:
    # current_month_start = datetime.utcnow().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    # new_registrations_month = User.query.filter(
    #     User.role.ilike('%Student%'),
    #     User.creation_date >= current_month_start # Assuming User.creation_date exists
    # ).count()

    return render_template('dashboard_index.html',
                           title="Dashboard Overview",
                           total_active_students=total_active_students,
                           overall_completion_rate=f"{overall_completion_rate:.2f}", # Format to 2 decimal places
                           new_registrations_month=new_registrations_month,
                           current_app=current_app)

# from flask import abort # Not strictly needed if using get_or_404

@dashboard_bp.route('/course/<int:course_id>')
@login_required
def course_performance_dashboard(course_id):
    course = Course.query.get_or_404(course_id) # Ensure course exists
    # The title is passed to base.html, course_name is for the h1 in the template itself
    return render_template('course_performance_dashboard.html',
                           title=f"Dashboard: {course.name}",
                           course_id=course.id,
                           course_name=course.name, current_app=current_app)

from pakmo.models import User # Ensure User model is imported

@dashboard_bp.route('/student/<int:student_id>')
@login_required
def student_detail_dashboard(student_id):
    # Fetch student, ensuring they exist. first_or_404 is good.
    # No specific role check here, as any user ID might be valid to view if authorized.
    # API will handle role-specific data if needed.
    student = User.query.filter_by(id=student_id).first_or_404(description="Student not found.")

    # Construct full name, handling None for last_name
    student_full_name = student.first_name
    if student.last_name:
        student_full_name += f" {student.last_name}"

    return render_template('student_detail_dashboard.html',
                           title=f"Student Dashboard: {student_full_name}",
                           student_id=student.id,
                           student_full_name=student_full_name,
                           student_first_name=student.first_name,
                           student_phone_number=student.phone_number,
                           current_app=current_app)

@dashboard_bp.route('/action_needed')
@login_required
def action_needed_dashboard():
    return render_template('action_needed_dashboard.html',
                           title="Action Needed Dashboard", current_app=current_app)

from pakmo.models import Department # Added Department import

@dashboard_bp.route('/departments')
@login_required
def department_list():
    # No data needs to be passed to template initially, JS will fetch.
    return render_template('department_list.html', title="Departments Overview", current_app=current_app)

@dashboard_bp.route('/department/<int:department_id>')
@login_required
def department_performance_dashboard(department_id):
    department = Department.query.get_or_404(department_id)
    return render_template('department_performance_dashboard.html',
                           title=f"Department: {department.name}",
                           department_id=department.id,
                           department_name=department.name, current_app=current_app)

@dashboard_bp.route('/course/<int:course_id>/health')
@login_required
def course_health_dashboard(course_id):
    course = Course.query.get_or_404(course_id) # Course model should already be imported
    return render_template('course_health_dashboard.html',
                           title=f"Health Dashboard: {course.name}",
                           course_id=course.id,
                           course_name=course.name, current_app=current_app)

@dashboard_bp.route('/departments/compare')
@login_required
def department_compare_dashboard():
    return render_template('department_compare_dashboard.html',
                           title="Departmental Performance Comparison", current_app=current_app)

@dashboard_bp.route('/trends')
@login_required
def trends_dashboard():
    return render_template('trends_dashboard.html',
                           title="Platform Trends", current_app=current_app)

@dashboard_bp.route('/course/<int:course_id>/leaderboard')
@login_required
def course_leaderboard_page(course_id):
    # Course model should already be imported due to other routes in this file
    course = Course.query.get_or_404(course_id)
    return render_template('leaderboard_course.html',
                           title=f"Leaderboard: {course.name}",
                           course_id=course.id,
                           course_name=course.name, current_app=current_app)

@dashboard_bp.route('/course_health_overview')
@login_required
def course_health_overview():
    courses = Course.query.order_by(Course.name).all()
    return render_template('dashboard/course_health_overview.html',
                           title="Course Health Overview",
                           courses=courses,
                           current_app=current_app)

@dashboard_bp.route('/leaderboard_overview')
@login_required
def leaderboard_overview():
    courses = Course.query.order_by(Course.name).all()
    return render_template('dashboard/leaderboard_overview.html',
                           title="Leaderboard Overview",
                           courses=courses,
                           current_app=current_app)

@dashboard_bp.route('/reports')
@login_required
def reports_dashboard():
    # Fetch data for filter dropdowns
    # Assuming User model has first_name, last_name attributes
    students = User.query.filter(User.role.ilike('%Student%')).order_by(User.first_name, User.last_name).all()

    # For 'contacted_by_id', it could be any user, or specifically users with roles like 'Admin', 'Teacher'.
    # For simplicity, let's assume any user could be a "contacter" or fetch users with non-student roles.
    # Or, more specifically, users who have actually made contact logs.
    # For now, let's fetch Admins and Teachers as potential contactors.
    contacters = User.query.filter(User.role.in_(['Admin', 'Teacher'])).order_by(User.first_name, User.last_name).all()
    if not contacters: # Fallback if no Admins/Teachers, list all users. This might be too many.
        contacters = User.query.order_by(User.first_name, User.last_name).all()


    courses = Course.query.order_by(Course.name).all()
    departments = Department.query.order_by(Department.name).all() # Added departments

    return render_template('reports_dashboard.html',
                           title="Generate Reports",
                           students=students,
                           contacters=contacters,
                           courses=courses,
                           departments=departments, current_app=current_app) # Pass departments to template
# More specific dashboard routes like /course_performance will be added later.
