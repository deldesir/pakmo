from io import BytesIO
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch

from flask_babel import gettext as _
from .base_report import ReportGeneratorBase, STYLES, NORMAL_STYLE, HEADING1_STYLE, HEADING2_STYLE
from .base_report import PDF_LEFT_MARGIN, PDF_RIGHT_MARGIN, PDF_TOP_MARGIN, PDF_BOTTOM_MARGIN
# Ensure datetime is available for all functions that use it.
from datetime import datetime
from reportlab.platypus import ListFlowable, ListItem # For lists if needed

# Note: report_config is not used for title in these direct functions yet,
# title is constructed or hardcoded. If report_config['title'] was to be used,
# the function signatures and title assignment would need adjustment.
# For now, translating literals within the functions.

class CoursePerformancePDFReport(ReportGeneratorBase):
    def __init__(self, course_name, data):
        # Translating the title part passed to super
        super().__init__(title=_("Course Performance Report: %(course_name)s") % {'course_name': course_name})
        self.course_name = course_name
        self.data = data # Expects data in a structured format

    def generate_report(self):
        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=letter,
                                leftMargin=PDF_LEFT_MARGIN, rightMargin=PDF_RIGHT_MARGIN,
                                topMargin=PDF_TOP_MARGIN, bottomMargin=PDF_BOTTOM_MARGIN)

        story = []
        # Title uses self.title which is now translated from __init__
        story.append(Paragraph(self.title, HEADING1_STYLE))
        story.append(Spacer(1, 0.2*inch))
        story.append(Paragraph(_("Further detailed sections and charts would be added here."), NORMAL_STYLE))

        try:
            doc.build(story, onFirstPage=self._add_header_footer_pdf, onLaterPages=self._add_header_footer_pdf)
        except Exception as e:
            print(f"Error building PDF: {e}")
            raise

        buffer.seek(0)
        return buffer

# Dummy placeholder functions for direct use by API routes
# (Will be replaced or updated with actual implementations)

def generate_contact_log_pdf(contact_logs_queryset, report_config=None):
    report_config = report_config or {}
    # If title is coming from report_config, ensure it's translated by the caller or here.
    # Assuming title in report_config is a static string if not already translated.
    title = report_config.get('title', _("Contact Log Report"))

    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter,
                            leftMargin=PDF_LEFT_MARGIN, rightMargin=PDF_RIGHT_MARGIN,
                            topMargin=PDF_TOP_MARGIN, bottomMargin=PDF_BOTTOM_MARGIN)
    story = []

    story.append(Paragraph(title, HEADING1_STYLE)) # Title is now translated
    story.append(Spacer(1, 0.2 * inch))
    # Using a translatable string for "Report generated on:"
    report_gen_text = _("Report generated on: %(datetime)s UTC") % {'datetime': datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')}
    story.append(Paragraph(report_gen_text, NORMAL_STYLE))
    story.append(Spacer(1, 0.2 * inch))

    if not contact_logs_queryset:
        story.append(Paragraph(_("No contact logs found for the selected criteria."), NORMAL_STYLE))
    else:
        table_data = [
            [_("Date"), _("Student"), _("Course"), _("Contacted By"), _("Method"), _("Reason"), _("Notes Snippet")]
        ]
        for log in contact_logs_queryset:
            student_name = f"{log.student.first_name} {log.student.last_name or ''}".strip() if log.student else _("N/A")
            course_name = log.course.name if log.course else _("N/A")
            contacted_by_name = f"{log.contacted_by.first_name} {log.contacted_by.last_name or ''}".strip() if log.contacted_by else _("N/A")
            notes_snippet = (log.notes[:97] + '...') if log.notes and len(log.notes) > 100 else (log.notes or _("N/A"))

            table_data.append([
                Paragraph(log.contact_date.strftime('%Y-%m-%d %H:%M') if log.contact_date else _("N/A"), NORMAL_STYLE), # Date itself not translated
                Paragraph(student_name, NORMAL_STYLE), # Names are data
                Paragraph(course_name, NORMAL_STYLE), # Course name is data
                Paragraph(contacted_by_name, NORMAL_STYLE), # Names are data
                Paragraph(log.method or _("N/A"), NORMAL_STYLE),
                Paragraph(log.reason or _("N/A"), NORMAL_STYLE),
                Paragraph(notes_snippet, NORMAL_STYLE) # Notes are data, "N/A" part translated
            ])

        col_widths = [1.2*inch, 1.2*inch, 1*inch, 1.2*inch, 0.8*inch, 1*inch, 2*inch]
        table = Table(table_data, colWidths=col_widths)
        # Table style itself doesn't contain user-visible strings
        style = TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#4F81BD")), # Header blue
            ('TEXTCOLOR',(0,0), (-1,0), colors.whitesmoke),
            ('ALIGN', (0,0), (-1,-1), 'LEFT'),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
            ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
            ('FONTSIZE', (0,0), (-1,0), 10),
            ('BOTTOMPADDING', (0,0), (-1,0), 10),
            ('BACKGROUND', (0,1), (-1,-1), colors.HexColor("#DCE6F1")), # Light blue for rows
            ('TEXTCOLOR', (0,1), (-1,-1), colors.black),
            ('FONTNAME', (0,1), (-1,-1), 'Helvetica'),
            ('FONTSIZE', (0,1), (-1,-1), 9),
            ('GRID', (0,0), (-1,-1), 0.5, colors.black),
            ('LEFTPADDING', (0,0), (-1,-1), 5),
            ('RIGHTPADDING', (0,0), (-1,-1), 5),
            ('TOPPADDING', (0,0), (-1,-1), 5),
            ('BOTTOMPADDING', (0,0), (-1,-1), 5),
        ])
        # Alternate row colors
        for i in range(1, len(table_data)):
            if i % 2 == 0: # Even rows (0-indexed data)
                style.add('BACKGROUND', (0,i), (-1,i), colors.HexColor("#B9CDE5")) # Slightly darker blue

        table.setStyle(style)
        story.append(table)

    # Using a generic header/footer for now if ReportGeneratorBase is not directly used by this function
    # If ReportGeneratorBase instance was passed or created, its methods could be used.
    # For simplicity, let's assume a simple build without custom onFirstPage for this direct function.
    # If header/footer is desired, one would typically wrap this in a class inheriting ReportGeneratorBase.
    try:
        doc.build(story) # Removed onFirstPage for this simpler direct function
    except Exception as e:
        print(f"Error building PDF: {e}")
        raise

    buffer.seek(0)
    return buffer

def generate_student_progress_pdf(student_user, enrollments_data, report_config=None):
    report_config = report_config or {}
    student_full_name = f"{student_user.first_name} {student_user.last_name or ''}".strip()
    # If title is from report_config, ensure it's translated there or here.
    # Default title construction needs translation.
    title = report_config.get('title', _("Student Progress Report: %(student_name)s") % {'student_name': student_full_name})

    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter,
                            leftMargin=PDF_LEFT_MARGIN, rightMargin=PDF_RIGHT_MARGIN,
                            topMargin=PDF_TOP_MARGIN, bottomMargin=PDF_BOTTOM_MARGIN)
    story = []

    story.append(Paragraph(title, HEADING1_STYLE))
    story.append(Spacer(1, 0.1 * inch))
    story.append(Paragraph(_("Student: %(student_name)s") % {'student_name': student_full_name}, NORMAL_STYLE))
    story.append(Paragraph(_("Email: %(email)s") % {'email': student_user.email}, NORMAL_STYLE))
    story.append(Paragraph(_("Department: %(department_name)s") % {'department_name': student_user.department.name if student_user.department else _("N/A")}, NORMAL_STYLE))
    report_gen_text = _("Report Generated: %(datetime)s UTC") % {'datetime': datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')}
    story.append(Paragraph(report_gen_text, NORMAL_STYLE))
    story.append(Spacer(1, 0.2 * inch))

    if not enrollments_data:
        story.append(Paragraph(_("No enrollments found for this student."), NORMAL_STYLE))
    else:
        sorted_enrollments = sorted(enrollments_data, key=lambda e: e.course.name if e.course else "")

        for enrollment in sorted_enrollments:
            if not enrollment.course:
                story.append(Paragraph(_("Encountered an enrollment without a course."), NORMAL_STYLE))
                continue

            story.append(Paragraph(_("Course: %(course_name)s") % {'course_name': enrollment.course.name}, HEADING2_STYLE))
            story.append(Paragraph(_("Enrollment Date: %(date)s") % {'date': enrollment.enrollment_date.strftime('%Y-%m-%d') if enrollment.enrollment_date else _("N/A")}, NORMAL_STYLE))
            story.append(Paragraph(_("Overall Progress: %(progress).2f%%") % {'progress': enrollment.progress_percentage}, NORMAL_STYLE))
            story.append(Paragraph(_("Status: %(status)s") % {'status': enrollment.status}, NORMAL_STYLE)) # Status itself is likely already translated if from model
            story.append(Paragraph(_("Last Activity: %(date)s") % {'date': enrollment.last_activity_date.strftime('%Y-%m-%d') if enrollment.last_activity_date else _("N/A")}, NORMAL_STYLE))
            story.append(Spacer(1, 0.1 * inch))

            if enrollment.course.activities:
                sorted_activities = sorted(enrollment.course.activities, key=lambda act: act.order_index)
                completed_activities_map = {comp.activity_id: comp.completion_date for comp in enrollment.activity_completions}

                activity_table_data = [
                    [Paragraph(_("Activity Name"), STYLES['Heading4']), Paragraph(_("Order"), STYLES['Heading4']), Paragraph(_("Status"), STYLES['Heading4']), Paragraph(_("Completion Date"), STYLES['Heading4'])]
                ]
                for activity in sorted_activities:
                    completion_status_text = _("Completed") if activity.id in completed_activities_map else _("Not Completed")
                    completion_date_obj = completed_activities_map.get(activity.id)
                    completion_date_str = completion_date_obj.strftime('%Y-%m-%d %H:%M') if completion_date_obj else _("N/A")

                    activity_table_data.append([
                        Paragraph(activity.name, NORMAL_STYLE), # Activity name is data
                        Paragraph(str(activity.order_index), NORMAL_STYLE),
                        Paragraph(completion_status_text, NORMAL_STYLE),
                        Paragraph(completion_date_str, NORMAL_STYLE)
                    ])

                activity_table = Table(activity_table_data, colWidths=[3*inch, 0.5*inch, 1.5*inch, 1.5*inch])
                activity_table.setStyle(TableStyle([
                    ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#C0C0C0")),
                    ('TEXTCOLOR',(0,0), (-1,0), colors.black),
                    ('ALIGN', (0,0), (-1,-1), 'LEFT'),
                    ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
                    ('GRID', (0,0), (-1,-1), 0.5, colors.black),
                    ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
                    ('LEFTPADDING', (0,0), (-1,-1), 3),
                    ('RIGHTPADDING', (0,0), (-1,-1), 3),
                ]))
                story.append(activity_table)
            else:
                story.append(Paragraph(_("No activities defined for this course."), NORMAL_STYLE))

            story.append(Spacer(1, 0.3 * inch))

    try:
        doc.build(story)
    except Exception as e:
        print(f"Error building Student Progress PDF: {e}")
        raise

    buffer.seek(0)
    return buffer

def generate_course_completions_pdf(course, completed_enrollments_data, report_config=None):
    report_config = report_config or {}
    title = report_config.get('title', _("Course Completion Report: %(course_name)s") % {'course_name': course.name})

    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter,
                            leftMargin=PDF_LEFT_MARGIN, rightMargin=PDF_RIGHT_MARGIN,
                            topMargin=PDF_TOP_MARGIN, bottomMargin=PDF_BOTTOM_MARGIN)
    story = []

    story.append(Paragraph(title, HEADING1_STYLE))
    story.append(Spacer(1, 0.1 * inch))
    story.append(Paragraph(_("Course: %(course_name)s") % {'course_name': course.name}, NORMAL_STYLE))
    story.append(Paragraph(_("Category: %(category)s") % {'category': (course.category or _("N/A"))}, NORMAL_STYLE))
    report_gen_text = _("Report Generated: %(datetime)s UTC") % {'datetime': datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')}
    story.append(Paragraph(report_gen_text, NORMAL_STYLE))
    story.append(Spacer(1, 0.2 * inch))

    if not completed_enrollments_data:
        story.append(Paragraph(_("No students have completed this course yet."), NORMAL_STYLE))
    else:
        sorted_enrollments = sorted(
            completed_enrollments_data,
            key=lambda e: (e.student.last_name or '', e.student.first_name or '') if e.student else ('', '')
        )

        table_data = [
            [Paragraph(_("Student Name"), STYLES['Heading4']), Paragraph(_("Email"), STYLES['Heading4']), Paragraph(_("Department"), STYLES['Heading4']), Paragraph(_("Completion Date"), STYLES['Heading4'])]
        ]
        for enrollment in sorted_enrollments:
            student = enrollment.student
            if not student: continue

            student_name = f"{student.first_name} {student.last_name or ''}".strip()
            student_email = student.email # Data
            department_name = student.department.name if student.department else _("N/A")
            completion_date_str = enrollment.last_activity_date.strftime('%Y-%m-%d') if enrollment.last_activity_date else _("N/A")

            table_data.append([
                Paragraph(student_name, NORMAL_STYLE), # Data
                Paragraph(student_email, NORMAL_STYLE), # Data
                Paragraph(department_name, NORMAL_STYLE), # Department name is data, N/A is translated
                Paragraph(completion_date_str, NORMAL_STYLE) # Date is data, N/A is translated
            ])

        col_widths = [2*inch, 2*inch, 1.5*inch, 1.5*inch]
        table = Table(table_data, colWidths=col_widths)
        # Table style is fine
        table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#4F81BD")),
            ('TEXTCOLOR',(0,0), (-1,0), colors.whitesmoke),
            ('ALIGN', (0,0), (-1,-1), 'LEFT'),
            ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
            ('GRID', (0,0), (-1,-1), 0.5, colors.black),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ]))
        story.append(table)

    try:
        doc.build(story)
    except Exception as e:
        print(f"Error building Course Completions PDF: {e}")
        raise

    buffer.seek(0)
    return buffer

def generate_department_summary_pdf(department, summary_stats, report_config=None):
    report_config = report_config or {}
    dept_name = summary_stats.get('department_name', _("N/A"))
    title = report_config.get('title', _("Department Summary: %(department_name)s") % {'department_name': dept_name})

    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter,
                            leftMargin=PDF_LEFT_MARGIN, rightMargin=PDF_RIGHT_MARGIN,
                            topMargin=PDF_TOP_MARGIN, bottomMargin=PDF_BOTTOM_MARGIN)
    story = []

    story.append(Paragraph(title, HEADING1_STYLE))
    story.append(Spacer(1, 0.1 * inch))
    story.append(Paragraph(_("Department: %(department_name)s") % {'department_name': dept_name}, NORMAL_STYLE))
    report_gen_text = _("Report Generated: %(datetime)s UTC") % {'datetime': datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')}
    story.append(Paragraph(report_gen_text, NORMAL_STYLE))
    story.append(Spacer(1, 0.2 * inch))

    story.append(Paragraph(_("Overall Statistics:"), HEADING2_STYLE))
    overall_stats_data = [
        [Paragraph(_("Metric"), STYLES['Heading4']), Paragraph(_("Value"), STYLES['Heading4'])],
        [Paragraph(_("Total Students (in dept)"), NORMAL_STYLE), Paragraph(str(summary_stats.get('total_students', _("N/A"))), NORMAL_STYLE)],
        [Paragraph(_("Total Enrollments (by these students)"), NORMAL_STYLE), Paragraph(str(summary_stats.get('total_enrollments_by_students', _("N/A"))), NORMAL_STYLE)],
        [Paragraph(_("Completed Enrollments"), NORMAL_STYLE), Paragraph(str(summary_stats.get('completed_enrollments_by_students', _("N/A"))), NORMAL_STYLE)],
        [Paragraph(_("Overall Completion Rate"), NORMAL_STYLE), Paragraph(_("%(rate).2f%%") % {'rate': summary_stats.get('overall_completion_rate', 0.0)}, NORMAL_STYLE)],
        [Paragraph(_("Average Progress (Active Enrollments)"), NORMAL_STYLE), Paragraph(_("%(progress).2f%%") % {'progress': summary_stats.get('average_progress_active_enrollments', 0.0)}, NORMAL_STYLE)],
    ]
    overall_stats_table = Table(overall_stats_data, colWidths=[3.5*inch, 3.5*inch]) # Column widths might need adjustment
    overall_stats_table.setStyle(TableStyle([
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('GRID', (0,0), (-1,-1), 0.5, colors.black),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
    ]))
    story.append(overall_stats_table)
    story.append(Spacer(1, 0.2 * inch))

    story.append(Paragraph(_("Courses Engaged With (by students in this department):"), HEADING2_STYLE))
    courses_engaged = summary_stats.get('courses_engaged_with', [])
    if not courses_engaged:
        story.append(Paragraph(_("No course engagement data available for students in this department."), NORMAL_STYLE))
    else:
        courses_table_data = [
            [Paragraph(_("Course Name"), STYLES['Heading4']), Paragraph(_("Students Enrolled (from Dept)"), STYLES['Heading4']), Paragraph(_("Students Completed (from Dept)"), STYLES['Heading4'])]
        ]
        for course_data in courses_engaged:
            courses_table_data.append([
                Paragraph(course_data.get('course_name', _("N/A")), NORMAL_STYLE), # Course name is data
                Paragraph(str(course_data.get('num_students_enrolled', _("N/A"))), NORMAL_STYLE),
                Paragraph(str(course_data.get('num_students_completed', _("N/A"))), NORMAL_STYLE)
            ])

        courses_table = Table(courses_table_data, colWidths=[3.5*inch, 2*inch, 2*inch]) # Column widths might need adjustment
        courses_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#C0C0C0")), # Header grey
            ('TEXTCOLOR',(0,0), (-1,0), colors.black),
            ('ALIGN', (0,0), (-1,-1), 'LEFT'),
            ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
            ('GRID', (0,0), (-1,-1), 0.5, colors.black),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ]))
        story.append(courses_table)

    try:
        doc.build(story)
    except Exception as e:
        print(f"Error building Department Summary PDF: {e}")
        raise

    buffer.seek(0)
    return buffer
