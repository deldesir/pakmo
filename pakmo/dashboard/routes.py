from flask import render_template, current_app, flash # Added flash
from flask_login import login_required
from flask_babel import _ # Added _ for translations
from . import dashboard_bp
# Temporarily adjust imports for Phase 1 migration
from pakmo.models import User, Person # Models that exist
from pakmo.models import OrganizationalUnit # Old Department is now OrganizationalUnit
# Models not yet implemented in Phase 1: Enrollment, Course
# from pakmo.models import Enrollment, Course
from sqlalchemy import func # For database functions like AVG, COUNT
from datetime import datetime, timedelta # For date calculations
from pakmo import db # Import db instance for session

@dashboard_bp.route('/')
@login_required
def index():
    total_active_students = 0 # Placeholder
    overall_completion_rate = 0.0 # Placeholder
    new_registrations_month = 0 # Placeholder
    total_users = User.query.count()

    return render_template('dashboard/dashboard_index.html',
                           title="Dashboard Overview",
                           total_active_students=total_active_students,
                           overall_completion_rate=f"{overall_completion_rate:.2f}",
                           new_registrations_month=new_registrations_month,
                           total_users=total_users,
                           current_app=current_app)

@dashboard_bp.route('/course/<int:course_id>')
@login_required
def course_performance_dashboard(course_id):
    flash(_('Course dashboards are temporarily disabled pending schema updates.'), 'info')
    return render_template('dashboard/course_performance_dashboard.html',
                           title="Course Dashboard (Disabled)",
                           course_id=course_id,
                           course_name="Course Name (Disabled)", current_app=current_app)

@dashboard_bp.route('/student/<int:person_id>')
@login_required
def student_detail_dashboard(person_id):
    person = Person.query.get_or_404(person_id)
    student_full_name = f"{person.first_name} {person.last_name or ''}".strip()
    user_account = User.query.filter_by(person_id=person.id).first()
    username = user_account.username if user_account else 'N/A'
    # student_phone_number = person.phone_number if hasattr(person, 'phone_number') else 'N/A'


    return render_template('dashboard/student_detail_dashboard.html',
                           title=f"Student Dashboard: {student_full_name}",
                           person_id=person.id,
                           student_full_name=student_full_name,
                           student_first_name=person.first_name,
                           # student_phone_number=student_phone_number,
                           username=username,
                           current_app=current_app)

@dashboard_bp.route('/action_needed')
@login_required
def action_needed_dashboard():
    flash(_('Action Needed dashboard is temporarily disabled pending schema updates.'), 'info')
    return render_template('dashboard/action_needed_dashboard.html',
                           title="Action Needed Dashboard (Disabled)", current_app=current_app)

@dashboard_bp.route('/departments') # Refers to OrganizationalUnits
@login_required
def department_list():
    flash(_('Department list is temporarily disabled pending schema updates.'), 'info')
    # org_units = OrganizationalUnit.query.order_by(OrganizationalUnit.name).all()
    return render_template('dashboard/department_list.html',
                            # departments=org_units, # Pass the correct variable
                            title="Organizational Units Overview (Disabled)", current_app=current_app)


@dashboard_bp.route('/department/<int:org_unit_id>')
@login_required
def department_performance_dashboard(org_unit_id):
    # department = OrganizationalUnit.query.get_or_404(org_unit_id)
    flash(_('Department dashboards are temporarily disabled pending schema updates.'), 'info')
    return render_template('dashboard/department_performance_dashboard.html',
                           title="Department Dashboard (Disabled)",
                           department_id=org_unit_id,
                           department_name="Org Unit Name (Disabled)", current_app=current_app)

@dashboard_bp.route('/course/<int:course_id>/health')
@login_required
def course_health_dashboard(course_id):
    flash(_('Course health dashboards are temporarily disabled pending schema updates.'), 'info')
    return render_template('dashboard/course_health_dashboard.html',
                           title="Course Health (Disabled)",
                           course_id=course_id,
                           course_name="Course Name (Disabled)", current_app=current_app)

@dashboard_bp.route('/departments/compare')
@login_required
def department_compare_dashboard():
    flash(_('Department comparison is temporarily disabled pending schema updates.'), 'info')
    return render_template('dashboard/department_compare_dashboard.html',
                           title="Department Comparison (Disabled)", current_app=current_app)

@dashboard_bp.route('/trends')
@login_required
def trends_dashboard():
    flash(_('Trends dashboard is temporarily disabled pending schema updates.'), 'info')
    return render_template('dashboard/trends_dashboard.html',
                           title="Platform Trends (Disabled)", current_app=current_app)

@dashboard_bp.route('/course/<int:course_id>/leaderboard')
@login_required
def course_leaderboard_page(course_id):
    flash(_('Course leaderboards are temporarily disabled pending schema updates.'), 'info')
    return render_template('dashboard/leaderboard_course.html',
                           title="Leaderboard (Disabled)",
                           course_id=course_id,
                           course_name="Course Name (Disabled)", current_app=current_app)

@dashboard_bp.route('/course_health_overview')
@login_required
def course_health_overview():
    flash(_('Course health overview is temporarily disabled pending schema updates.'), 'info')
    return render_template('dashboard/course_health_overview.html',
                           title="Course Health Overview (Disabled)",
                           courses=[],
                           current_app=current_app)

@dashboard_bp.route('/leaderboard_overview')
@login_required
def leaderboard_overview():
    flash(_('Leaderboard overview is temporarily disabled pending schema updates.'), 'info')
    return render_template('dashboard/leaderboard_overview.html',
                           title="Leaderboard Overview (Disabled)",
                           courses=[],
                           current_app=current_app)

@dashboard_bp.route('/reports')
@login_required
def reports_dashboard():
    persons = Person.query.order_by(Person.first_name, Person.last_name).all()
    courses_list = []
    org_units = OrganizationalUnit.query.order_by(OrganizationalUnit.name).all()

    flash(_('Report generation filters may be limited as schema is being updated.'), 'info')
    return render_template('dashboard/reports_dashboard.html',
                           title="Generate Reports (Limited)",
                           students=persons,
                           contacters=persons,
                           courses=courses_list,
                           departments=org_units,
                           current_app=current_app)
