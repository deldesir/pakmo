from flask import Blueprint, request, jsonify, send_file, current_app
from flask_babel import _
from flask_login import login_required, current_user
from datetime import datetime, date, timedelta

from pakmo import db
# Temporarily adjust imports for Phase 1 migration
from pakmo.models import ContactLog, User, Person # Models that exist or are adapted
from pakmo.models import OrganizationalUnit # Renamed from old Department
# Models not yet implemented in Phase 1: Course, Enrollment, ActivityCompletion
# from pakmo.models import Course, Enrollment, ActivityCompletion
from sqlalchemy.orm import selectinload

# Import dummy generator functions (actual implementations will replace these)
# These generators will also need updates if they directly use old models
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

def prepare_report_response(buffer, base_filename, report_format):
    mimetype = 'application/pdf' if report_format == 'pdf' else 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
    filename = f"{base_filename}.{report_format}"
    return send_file(buffer, as_attachment=True, download_name=filename, mimetype=mimetype)

@reports_bp.route('/contact_log', methods=['POST'])
@login_required
def report_contact_log():
    filters = request.get_json() or {}
    report_format = filters.get('report_format', 'pdf').lower()

    # Adapted query for new ContactLog structure
    query = ContactLog.query.options(
        db.joinedload(ContactLog.student_person).selectinload(Person.user_account),
        db.joinedload(ContactLog.contacted_by_person)
        # Course link removed from ContactLog model for now
    )

    if filters.get('student_person_id'):
        query = query.filter(ContactLog.student_person_id == filters.get('student_person_id'))
    if filters.get('contacted_by_person_id'):
        query = query.filter(ContactLog.contacted_by_person_id == filters.get('contacted_by_person_id'))
    # Course filter removed

    start_date_str = filters.get('start_date')
    end_date_str = filters.get('end_date')
    if start_date_str:
        try:
            start_date = datetime.fromisoformat(start_date_str).date()
            query = query.filter(ContactLog.contact_date >= start_date)
        except ValueError: return jsonify({"error": _("Invalid start_date format.")}), 400
    if end_date_str:
        try:
            end_date = datetime.fromisoformat(end_date_str).date()
            query = query.filter(ContactLog.contact_date < (end_date + timedelta(days=1)))
        except ValueError: return jsonify({"error": _("Invalid end_date format.")}), 400

    logs = query.order_by(ContactLog.contact_date.desc()).all()
    filename_base = f"contact_log_report_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"

    # Assuming PDF/DOCX generators are updated or can handle simplified data
    if report_format == 'pdf': buffer = generate_contact_log_pdf(logs)
    elif report_format == 'docx': buffer = generate_contact_log_docx(logs)
    else: return jsonify({"error": _("Unsupported report format.")}), 400
    return prepare_report_response(buffer, filename_base, report_format)

@reports_bp.route('/student/<int:person_id>/progress', methods=['POST'])
@login_required
def report_student_progress(person_id):
    return jsonify({"message": _("Student progress report temporarily disabled pending schema updates.")}), 503

@reports_bp.route('/course/<int:course_id>/completions', methods=['POST'])
@login_required
def report_course_completions(course_id):
    return jsonify({"message": _("Course completions report temporarily disabled pending schema updates.")}), 503

@reports_bp.route('/department/<int:org_unit_id>/summary', methods=['POST']) # department_id is now org_unit_id
@login_required
def report_department_summary(org_unit_id):
    # department = OrganizationalUnit.query.get_or_404(org_unit_id) # Use OrganizationalUnit
    # summary_stats = {"department_name": department.name, "total_students": 0} # Placeholder
    # This route is temporarily disabled as it depends on Enrollments, Courses etc.
    return jsonify({"message": _("Department summary report temporarily disabled pending schema updates.")}), 503
