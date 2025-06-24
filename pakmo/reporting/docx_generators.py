from docx import Document
from docx.shared import Inches, Pt
from io import BytesIO
from flask_babel import gettext as _ # Moved import to the top
from datetime import datetime # For report generation date

from .base_report import ReportGeneratorBase
# No specific styles from base_report are directly used here yet, but could be.

class CoursePerformanceDOCXReport(ReportGeneratorBase):
    def __init__(self, course_name, data):
        super().__init__(title=_("Course Performance Report: %(course_name)s") % {'course_name': course_name})
        self.course_name = course_name # Still useful for internal logic if needed
        self.data = data

    def generate_report(self):
        document = Document()
        self._add_header_docx(document) # Uses self.title which is now translated
        # The main heading in the document body can also use self.title
        document.add_heading(self.title, level=1)
        document.add_paragraph(_("Further detailed sections and tables would be added here."))
        buffer = BytesIO()
        try:
            document.save(buffer)
        except Exception as e:
            print(f"Error saving DOCX to buffer: {e}")
            raise
        buffer.seek(0)
        return buffer

# Dummy placeholder functions for direct use by API routes
# flask_babel import moved to top
# datetime import moved to top

def generate_contact_log_docx(contact_logs_queryset, report_config=None):
    report_config = report_config or {}
    title = report_config.get('title', _("Contact Log Report"))

    document = Document()
    document.add_heading(title, level=1)
    report_gen_text = _("Report generated on: %(datetime)s UTC") % {'datetime': datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')}
    document.add_paragraph(report_gen_text)
    document.add_paragraph() # Spacer

    if not contact_logs_queryset:
        document.add_paragraph(_("No contact logs found for the selected criteria."))
    else:
        headers = [_("Date"), _("Student"), _("Course"), _("Contacted By"), _("Method"), _("Reason"), _("Notes")]
        table = document.add_table(rows=1, cols=len(headers))
        table.style = 'TableGrid'

        hdr_cells = table.rows[0].cells
        for i, header_name in enumerate(headers):
            hdr_cells[i].text = header_name

        for log in contact_logs_queryset:
            row_cells = table.add_row().cells
            student_name = f"{log.student.first_name} {log.student.last_name or ''}".strip() if log.student else _("N/A")
            course_name = log.course.name if log.course else _("N/A") # Course name is data
            contacted_by_name = f"{log.contacted_by.first_name} {log.contacted_by.last_name or ''}".strip() if log.contacted_by else _("N/A")
            notes_display = (log.notes[:200] + '...') if log.notes and len(log.notes) > 200 else (log.notes or _("N/A"))

            row_cells[0].text = log.contact_date.strftime('%Y-%m-%d %H:%M') if log.contact_date else _("N/A") # Date is data
            row_cells[1].text = student_name # Name is data
            row_cells[2].text = course_name # Course name is data
            row_cells[3].text = contacted_by_name # Name is data
            row_cells[4].text = log.method or _("N/A")
            row_cells[5].text = log.reason or _("N/A")
            row_cells[6].text = notes_display # Notes are data, N/A is translated

    buffer = BytesIO()
    try:
        document.save(buffer)
    except Exception as e:
        print(f"Error saving DOCX to buffer: {e}")
        raise
    buffer.seek(0)
    return buffer

def generate_student_progress_docx(student_user, enrollments_data, report_config=None):
    report_config = report_config or {}
    student_full_name = f"{student_user.first_name} {student_user.last_name or ''}".strip()
    title = report_config.get('title', _("Student Progress Report: %(student_name)s") % {'student_name': student_full_name})

    document = Document()
    document.add_heading(title, level=1)
    document.add_paragraph(_("Student: %(student_name)s") % {'student_name': student_full_name})
    document.add_paragraph(_("Email: %(email)s") % {'email': student_user.email})
    document.add_paragraph(_("Department: %(department_name)s") % {'department_name': student_user.department.name if student_user.department else _("N/A")})
    report_gen_text = _("Report Generated: %(datetime)s UTC") % {'datetime': datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')}
    document.add_paragraph(report_gen_text)
    document.add_paragraph()

    if not enrollments_data:
        document.add_paragraph(_("No enrollments found for this student."))
    else:
        sorted_enrollments = sorted(enrollments_data, key=lambda e: e.course.name if e.course else "")

        for enrollment in sorted_enrollments:
            if not enrollment.course:
                document.add_paragraph(_("Error: Enrollment record missing course data."))
                continue

            document.add_heading(_("Course: %(course_name)s") % {'course_name': enrollment.course.name}, level=2)
            document.add_paragraph(_("Enrollment Date: %(date)s") % {'date': enrollment.enrollment_date.strftime('%Y-%m-%d') if enrollment.enrollment_date else _("N/A")})
            document.add_paragraph(_("Overall Progress: %(progress).2f%%") % {'progress': enrollment.progress_percentage})
            document.add_paragraph(_("Status: %(status)s") % {'status': enrollment.status}) # Status from model property
            document.add_paragraph(_("Last Activity: %(date)s") % {'date': enrollment.last_activity_date.strftime('%Y-%m-%d') if enrollment.last_activity_date else _("N/A")})

            document.add_paragraph(_("Activities:"))
            if enrollment.course.activities:
                sorted_activities = sorted(enrollment.course.activities, key=lambda act: act.order_index)
                completed_activities_map = {comp.activity_id: comp.completion_date for comp in enrollment.activity_completions}

                activity_table = document.add_table(rows=1, cols=4)
                activity_table.style = 'TableGrid'
                hdr_cells = activity_table.rows[0].cells
                hdr_cells[0].text = _("Activity Name")
                hdr_cells[1].text = _("Order")
                hdr_cells[2].text = _("Status")
                hdr_cells[3].text = _("Completion Date")

                for activity in sorted_activities:
                    row_cells = activity_table.add_row().cells
                    completion_status_text = _("Completed") if activity.id in completed_activities_map else _("Not Completed")
                    completion_date_obj = completed_activities_map.get(activity.id)
                    completion_date_str = completion_date_obj.strftime('%Y-%m-%d %H:%M') if completion_date_obj else _("N/A")

                    row_cells[0].text = activity.name # Activity name is data
                    row_cells[1].text = str(activity.order_index) # Order is data
                    row_cells[2].text = completion_status_text
                    row_cells[3].text = completion_date_str # Date is data, N/A is translated
            else:
                document.add_paragraph(_("No activities defined for this course."))
            document.add_paragraph() # Spacer

    buffer = BytesIO()
    try:
        document.save(buffer)
    except Exception as e:
        print(f"Error saving Student Progress DOCX to buffer: {e}")
        raise
    buffer.seek(0)
    return buffer

def generate_course_completions_docx(course, completed_enrollments_data, report_config=None):
    report_config = report_config or {}
    title = report_config.get('title', _("Course Completion Report: %(course_name)s") % {'course_name': course.name})

    document = Document()
    document.add_heading(title, level=1)
    document.add_paragraph(_("Course: %(course_name)s") % {'course_name': course.name})
    document.add_paragraph(_("Category: %(category)s") % {'category': (course.category or _("N/A"))})
    report_gen_text = _("Report Generated: %(datetime)s UTC") % {'datetime': datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')}
    document.add_paragraph(report_gen_text)
    document.add_paragraph()

    if not completed_enrollments_data:
        document.add_paragraph(_("No students have completed this course yet."))
    else:
        sorted_enrollments = sorted(
            completed_enrollments_data,
            key=lambda e: (e.student.last_name or '', e.student.first_name or '') if e.student else ('', '')
        )

        headers = [_("Student Name"), _("Email"), _("Department"), _("Completion Date")]
        table = document.add_table(rows=1, cols=len(headers))
        table.style = 'TableGrid'
        hdr_cells = table.rows[0].cells
        for i, header_name in enumerate(headers):
            hdr_cells[i].text = header_name

        for enrollment in sorted_enrollments:
            student = enrollment.student
            if not student: continue

            row_cells = table.add_row().cells
            row_cells[0].text = f"{student.first_name} {student.last_name or ''}".strip() # Data
            row_cells[1].text = student.email # Data
            row_cells[2].text = student.department.name if student.department else _("N/A")
            row_cells[3].text = enrollment.last_activity_date.strftime('%Y-%m-%d') if enrollment.last_activity_date else _("N/A")

    buffer = BytesIO()
    try:
        document.save(buffer)
    except Exception as e:
        print(f"Error saving Course Completions DOCX to buffer: {e}")
        raise
    buffer.seek(0)
    return buffer

def generate_department_summary_docx(department, summary_stats, report_config=None):
    report_config = report_config or {}
    dept_name = summary_stats.get('department_name', _("N/A"))
    title = report_config.get('title', _("Department Summary: %(department_name)s") % {'department_name': dept_name})

    document = Document()
    document.add_heading(title, level=1)
    document.add_paragraph(_("Department: %(department_name)s") % {'department_name': dept_name})
    report_gen_text = _("Report Generated: %(datetime)s UTC") % {'datetime': datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')}
    document.add_paragraph(report_gen_text)
    document.add_paragraph()

    document.add_heading(_("Overall Statistics"), level=2)
    document.add_paragraph(_("Total Students (in dept): %(count)s") % {'count': summary_stats.get('total_students', _("N/A"))})
    document.add_paragraph(_("Total Enrollments (by these students): %(count)s") % {'count': summary_stats.get('total_enrollments_by_students', _("N/A"))})
    document.add_paragraph(_("Completed Enrollments: %(count)s") % {'count': summary_stats.get('completed_enrollments_by_students', _("N/A"))})
    document.add_paragraph(_("Overall Completion Rate: %(rate).2f%%") % {'rate': summary_stats.get('overall_completion_rate', 0.0)})
    document.add_paragraph(_("Average Progress (Active Enrollments): %(progress).2f%%") % {'progress': summary_stats.get('average_progress_active_enrollments', 0.0)})
    document.add_paragraph()

    document.add_heading(_("Courses Engaged With (by students in this department)"), level=2)
    courses_engaged = summary_stats.get('courses_engaged_with', [])
    if not courses_engaged:
        document.add_paragraph(_("No course engagement data available for students in this department."))
    else:
        headers = [_("Course Name"), _("Students Enrolled (from Dept)"), _("Students Completed (from Dept)")]
        table = document.add_table(rows=1, cols=len(headers))
        table.style = 'TableGrid'
        hdr_cells = table.rows[0].cells
        for i, header_name in enumerate(headers):
            hdr_cells[i].text = header_name

        for course_data in courses_engaged:
            row_cells = table.add_row().cells
            row_cells[0].text = course_data.get('course_name', _("N/A")) # Data
            row_cells[1].text = str(course_data.get('num_students_enrolled', _("N/A")))
            row_cells[2].text = str(course_data.get('num_students_completed', _("N/A")))

    buffer = BytesIO()
    try:
        document.save(buffer)
    except Exception as e:
        print(f"Error saving Department Summary DOCX to buffer: {e}")
        raise
    buffer.seek(0)
    return buffer
