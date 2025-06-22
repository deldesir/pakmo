from flask import render_template, current_app
from flask_login import login_required
from . import dashboard_bp

@dashboard_bp.route('/')
@login_required
def index():
    # This will eventually render the main dashboard page
    # For now, a placeholder response or a very simple template.
    # return "Dashboard Blueprint Index - Placeholder"
    # Let's assume we'll create a simple dashboard_index.html for it.
    return render_template('dashboard_index.html', title="Dashboard Overview", current_app=current_app)

from pakmo.models import Course # To verify course exists before rendering template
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
