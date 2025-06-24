from flask import Blueprint, request, jsonify, send_file, current_app
from flask_babel import _  # Import _ for translations
from flask_login import login_required, current_user
from datetime import datetime, date, timedelta # Ensure date and timedelta are imported

from pakmo import db
from pakmo.models import ContactLog, User, Course, Department, Enrollment, ActivityCompletion # ActivityCompletion for properties
from sqlalchemy.orm import selectinload # Ensure selectinload is imported

# Import dummy generator functions (actual implementations will replace these)
from pakmo.reporting.pdf_generators import (
    generate_contact_log_pdf,
    generate_student_progress_pdf,
    generate_course_completions_pdf,
    generate_department_summary_pdf
)
from pakmo.reporting.docx_generators import (
    generate_contact_log_docx,
    generate_student_progress_docx,
    generate_course_completions_docx,
    generate_department_summary_docx
)

reports_bp = Blueprint('reports_api', __name__)

# Helper to determine filename and mimetype
def prepare_report_response(buffer, base_filename, report_format):
    mimetype = 'application/pdf' if report_format == 'pdf' else 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
    filename = f"{base_filename}.{report_format}"
    return send_file(buffer, as_attachment=True, download_name=filename, mimetype=mimetype)

@reports_bp.route('/contact_log', methods=['POST'])
@login_required
def report_contact_log():
    filters = request.get_json() or {}
    report_format = filters.get('report_format', 'pdf').lower()

    # Basic data fetching (actual filtering to be refined in real implementation)
    query = ContactLog.query.options(
        db.joinedload(ContactLog.student).joinedload(User.department), # Eager load student and their department
        db.joinedload(ContactLog.contacted_by), # Eager load admin/teacher who made contact
        db.joinedload(ContactLog.course) # Eager load course if present
    )

    if filters.get('student_id'):
        query = query.filter(ContactLog.student_id == filters.get('student_id'))
    if filters.get('contacted_by_id'):
        query = query.filter(ContactLog.contacted_by_id == filters.get('contacted_by_id'))
    if filters.get('course_id'):
        query = query.filter(ContactLog.course_id == filters.get('course_id'))

    start_date_str = filters.get('start_date')
    end_date_str = filters.get('end_date')
    if start_date_str:
        try:
            start_date = datetime.fromisoformat(start_date_str).date()
            query = query.filter(ContactLog.contact_date >= start_date)
        except ValueError:
            return jsonify({"error": _("Invalid start_date format. Use YYYY-MM-DD.")}), 400
    if end_date_str:
        try:
            end_date = datetime.fromisoformat(end_date_str).date()
            # Add one day to end_date to make the filter inclusive for the whole day
            query = query.filter(ContactLog.contact_date < (end_date + timedelta(days=1)))
        except ValueError:
            return jsonify({"error": _("Invalid end_date format. Use YYYY-MM-DD.")}), 400

    logs = query.order_by(ContactLog.contact_date.desc()).all()

    filename_base = f"contact_log_report_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"

    if report_format == 'pdf':
        buffer = generate_contact_log_pdf(logs)
    elif report_format == 'docx':
        buffer = generate_contact_log_docx(logs)
    else:
        return jsonify({"error": _("Unsupported report format. Use 'pdf' or 'docx'.")}), 400

    return prepare_report_response(buffer, filename_base, report_format)

@reports_bp.route('/student/<int:student_id>/progress', methods=['POST'])
@login_required
def report_student_progress(student_id):
    student = User.query.get_or_404(student_id)
    # Fetch enrollments and their details
    enrollments = Enrollment.query.options(
        db.joinedload(Enrollment.course),
        db.joinedload(Enrollment.activity_completions) # For progress calculation
    ).filter_by(student_id=student.id).order_by(Enrollment.enrollment_date.desc()).all()

    data = request.get_json() or {}
    report_format = data.get('report_format', 'pdf').lower()
    filename_base = f"student_{student_id}_progress_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"

    if report_format == 'pdf':
        buffer = generate_student_progress_pdf(student, enrollments)
    elif report_format == 'docx':
        buffer = generate_student_progress_docx(student, enrollments)
    else:
        return jsonify({"error": _("Unsupported report format. Use 'pdf' or 'docx'.")}), 400
    return prepare_report_response(buffer, filename_base, report_format)

@reports_bp.route('/course/<int:course_id>/completions', methods=['POST'])
@login_required
def report_course_completions(course_id):
    course = Course.query.get_or_404(course_id)
    # Fetch enrollments that are completed, with student and department info
    completed_enrollments = Enrollment.query.options(
        db.joinedload(Enrollment.student).joinedload(User.department)
    ).filter_by(course_id=course.id).filter(Enrollment.status == "Completed").all()

    data = request.get_json() or {}
    report_format = data.get('report_format', 'pdf').lower()
    filename_base = f"course_{course_id}_completions_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"

    if report_format == 'pdf':
        buffer = generate_course_completions_pdf(course, completed_enrollments)
    elif report_format == 'docx':
        buffer = generate_course_completions_docx(course, completed_enrollments)
    else:
        return jsonify({"error": _("Unsupported report format. Use 'pdf' or 'docx'.")}), 400
    return prepare_report_response(buffer, filename_base, report_format)

@reports_bp.route('/department/<int:department_id>/summary', methods=['POST'])
@login_required
def report_department_summary(department_id):
    department = Department.query.get_or_404(department_id)
    # For dummy, just pass department object. Real stats would be calculated.
    # Example: use data from /api/v1/departments/performance_summary or similar logic
    # summary_stats = {"name": department.name, "id": department.id, "total_users": len(department.users)}

    # Eager load users, their enrollments, course for each enrollment, and activity_completions for each enrollment
    department = Department.query.options(
        selectinload(Department.users).selectinload(User.enrollments).selectinload(Enrollment.course),
        selectinload(Department.users).selectinload(User.enrollments).selectinload(Enrollment.activity_completions)
    ).get_or_404(department_id)

    student_users = [user for user in department.users if 'Student' in user.role]
    total_students_in_dept = len(student_users)

    dept_total_enrollments = 0
    dept_completed_enrollments = 0
    active_enrollments_progress_sum = 0.0
    active_enrollments_count = 0
    course_engagement_map = {} # course_id -> {name, enrolled_count, completed_count}

    if student_users:
        for student in student_users:
            for enrollment in student.enrollments: # enrollments are preloaded
                if not enrollment.course: continue # Should ideally not happen

                dept_total_enrollments += 1
                # Accessing enrollment.status and enrollment.progress_percentage will use preloaded activity_completions
                if enrollment.status == "Completed":
                    dept_completed_enrollments += 1
                elif enrollment.status != "Inactive": # Active includes "In Progress", "Just Started"
                    active_enrollments_progress_sum += enrollment.progress_percentage
                    active_enrollments_count += 1

                # For course engagement stats
                course_id = enrollment.course_id
                if course_id not in course_engagement_map:
                    course_engagement_map[course_id] = {
                        'course_name': enrollment.course.name,
                        'num_students_enrolled': 0,
                        'num_students_completed': 0
                    }
                course_engagement_map[course_id]['num_students_enrolled'] += 1
                if enrollment.status == "Completed":
                    course_engagement_map[course_id]['num_students_completed'] += 1

    overall_completion_rate = (dept_completed_enrollments / dept_total_enrollments) * 100 if dept_total_enrollments > 0 else 0.0
    average_progress_active = active_enrollments_progress_sum / active_enrollments_count if active_enrollments_count > 0 else 0.0

    courses_engaged_with_list = [
        {"course_id": cid, **cdata} for cid, cdata in sorted(course_engagement_map.items(), key=lambda item: item[1]['course_name'])
    ]

    summary_stats = {
        "department_name": department.name,
        "total_students": total_students_in_dept,
        "total_enrollments_by_students": dept_total_enrollments,
        "completed_enrollments_by_students": dept_completed_enrollments,
        "overall_completion_rate": overall_completion_rate,
        "average_progress_active_enrollments": average_progress_active,
        "courses_engaged_with": courses_engaged_with_list
    }

    data = request.get_json() or {}
    report_format = data.get('report_format', 'pdf').lower()
    filename_base = f"department_{department_id}_summary_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"

    if report_format == 'pdf':
        buffer = generate_department_summary_pdf(department, summary_stats)
    elif report_format == 'docx':
        buffer = generate_department_summary_docx(department, summary_stats)
    else:
        return jsonify({"error": _("Unsupported report format. Use 'pdf' or 'docx'.")}), 400
    return prepare_report_response(buffer, filename_base, report_format)
