from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField, SelectField, BooleanField, TextAreaField # Added BooleanField and TextAreaField
from wtforms.validators import DataRequired, Email, EqualTo, Length, Optional, ValidationError, NumberRange # Added NumberRange
from flask_babel import lazy_gettext as _l
from .models import User, Person # Import User and Person models for validation

class RegistrationForm(FlaskForm):
    first_name = StringField(_l('First Name'), validators=[DataRequired(), Length(min=1, max=100)])
    last_name = StringField(_l('Last Name'), validators=[Optional(), Length(max=100)])
    username = StringField(_l('Username'), validators=[DataRequired(), Length(min=3, max=100)])
    email = StringField(_l('Email'), validators=[DataRequired(), Email(), Length(max=255)]) # For Person.email
    password = PasswordField(_l('Password'), validators=[DataRequired(), EqualTo('confirm_password', message=_l('Passwords must match'))])
    confirm_password = PasswordField(_l('Confirm Password'), validators=[DataRequired()])
    # department_id = SelectField(_l('Department'), coerce=int, validators=[DataRequired()]) # Removed for now
    submit = SubmitField(_l('Register'))

    def validate_username(self, username):
        user = User.query.filter_by(username=username.data.strip()).first()
        if user:
            raise ValidationError(_l('Username already exists. Please choose a different one.'))

    def validate_email(self, email):
        # This email is for the Person model
        person = Person.query.filter_by(email=email.data.strip().lower()).first()
        if person:
            raise ValidationError(_l('Email address already registered to a person. Please choose a different one or login.'))

class LoginForm(FlaskForm):
    username = StringField(_l('Username'), validators=[DataRequired()]) # Changed from email
    password = PasswordField(_l('Password'), validators=[DataRequired()])
    remember_me = BooleanField(_l('Remember Me'))
    submit = SubmitField(_l('Login'))

class AddCourseForm(FlaskForm):
    name = StringField(_l('Course Name'), validators=[DataRequired(), Length(max=150)])
    category = StringField(_l('Category'), validators=[Optional(), Length(max=100)]) # Optional is from wtforms.validators
    submit = SubmitField(_l('Add Course'))

class EditCourseForm(FlaskForm):
    name = StringField(_l('Course Name'), validators=[DataRequired(), Length(max=150)]) # Length is from wtforms.validators
    category = StringField(_l('Category'), validators=[Optional(), Length(max=100)])
    submit = SubmitField(_l('Save Changes'))

from flask_wtf.file import FileField, FileRequired, FileAllowed # This import is correctly placed later in user's code, but good to note it's separate

# Removed UserUpdateForm

class CourseProgressImportForm(FlaskForm):
    course_id = SelectField(_l('Course'), coerce=int, validators=[DataRequired()])
    csv_file = FileField(_l('CSV File'), validators=[FileRequired(), FileAllowed(['csv'], _l('CSV files only!'))])
    submit = SubmitField(_l('Import Course Progress'))

class EditUserForm(FlaskForm):
    first_name = StringField(_l('First Name'), validators=[DataRequired(), Length(min=1, max=100)])
    last_name = StringField(_l('Last Name'), validators=[Optional(), Length(max=100)])
    email = StringField(_l('Email (Person)'), validators=[DataRequired(), Email(), Length(max=255)])
    username = StringField(_l('Username (Login)'), validators=[DataRequired(), Length(min=3, max=100)])
    phone_number = StringField(_l('Phone Number'), validators=[Optional(), Length(max=20)])
    professional_phone_number = StringField(_l('Professional Phone Number'), validators=[Optional(), Length(max=20)])
    # department_id is now organizational_unit_id, linking to OrganizationalUnit model
    organizational_unit_id = SelectField(_l('Organizational Unit'), coerce=int, validators=[Optional()])
    # role = StringField(_l('Role'), validators=[DataRequired(), Length(max=50)]) # Role string removed, handled by UserRole relationships
    password = PasswordField(_l('Password'), validators=[Optional(), EqualTo('confirm_password', message=_l('Passwords must match.'))])
    confirm_password = PasswordField(_l('Confirm Password'), validators=[Optional()])

    # Fields for initial SchoolMembership - only relevant for new users in this form
    initial_school_id = SelectField(_l('Assign to School (Initial)'), coerce=int, validators=[Optional()])
    initial_role = SelectField(_l('Assign Role (Initial)'),
                               choices=[ # Static choices, could be dynamic from model later
                                   ('', _l('-- Select Initial Role --')),
                                   ('student', _l('Student')),
                                   ('teacher', _l('Teacher')),
                                   ('admin', _l('Admin')),
                                   ('staff', _l('Staff')),
                                   ('guardian', _l('Guardian'))
                               ],
                               validators=[Optional()])
    submit = SubmitField(_l('Save Changes'))

    def __init__(self, original_username=None, original_email=None, is_new_user=False, *args, **kwargs):
        super(EditUserForm, self).__init__(*args, **kwargs)
        self.original_username = original_username # For User.username
        self.original_email = original_email     # For Person.email
        self.is_new_user = is_new_user

        if self.is_new_user:
            self.password.validators = [DataRequired(), EqualTo('confirm_password', message=_l('Passwords must match.'))]
            self.confirm_password.validators = [DataRequired()]
            self.username.validators.append(DataRequired()) # Username required for new user
            self.email.validators.append(DataRequired())    # Email required for new person
            self.initial_school_id.validators = [DataRequired(message=_l("Please select a school for the new user."))]
            self.initial_role.validators = [DataRequired(message=_l("Please select a role for the new user."))]
            self.submit.label.text = _l('Add User, Person & School Membership')
        else:
            self.password.validators = [Optional(), EqualTo('confirm_password', message=_l('Passwords must match.'))]
            self.confirm_password.validators = [Optional()]
            # Hide or disable initial_school_id and initial_role if not a new user
            # This is better handled in the template, but clear validators if not new:
            self.initial_school_id.validators = [Optional()]
            self.initial_role.validators = [Optional()]
            self.submit.label.text = _l('Save Changes')
            # We won't show these fields in the template for existing users for now.

    def validate_username(self, username_field):
        username_data = username_field.data.strip()
        if self.is_new_user or (self.original_username and username_data != self.original_username):
            user = User.query.filter_by(username=username_data).first()
            if user:
                raise ValidationError(_l('This username is already taken.'))

    def validate_email(self, email_field):
        # This email is for the Person model
        email_data = email_field.data.strip().lower()
        if self.is_new_user or (self.original_email and email_data != self.original_email.lower()):
            person = Person.query.filter_by(email=email_data).first()
            if person:
                raise ValidationError(_l('This email address is already registered to a person.'))

class EditContactLogForm(FlaskForm):
    method = StringField(_l('Contact Method'), validators=[Optional(), Length(max=50)])
    reason = StringField(_l('Reason for Contact'), validators=[Optional(), Length(max=255)])
    notes = TextAreaField(_l('Notes'), validators=[Optional(), Length(max=2000)]) # Max length example
    submit = SubmitField(_l('Save Changes to Log'))

class MessageTemplateForm(FlaskForm):
    name = StringField(_l('Template Name'),
                       validators=[DataRequired(), Length(min=3, max=100)],
                       description=_l("A unique name for the template, e.g., 'action_needed_whatsapp' or 'welcome_email'. Use underscores for spaces."))
    template_text = TextAreaField(_l('Template Content'),
                                  validators=[DataRequired()],
                                  description=_l("The actual message. Use placeholders like {{student_name}}, {{course_name}}, {{admin_name}} where appropriate. These will be replaced with actual values when the message is generated."))
    description = TextAreaField(_l('Description (Optional)'),
                                validators=[Optional(), Length(max=500)],
                                description=_l("A brief explanation of when or where this template is intended to be used."))
    submit = SubmitField(_l('Save Template'))

    # Add custom validator for name uniqueness if creating new, or if name changed during edit
    # For now, relying on db unique constraint. If fine-grained form error needed, implement:
    # def validate_name(self, name):
    #     # Logic to check if name exists, considering if it's an edit of the same item
    #     pass

class SiteSettingsForm(FlaskForm):
    action_needed_whatsapp_default_template_name = SelectField(
        _l('Default WhatsApp Template for "Action Needed" Dashboard'),
        validators=[Optional()],
        description=_l("Select the default message template to use for WhatsApp messages initiated from the Action Needed dashboard. If 'None' or empty, a hardcoded default will be used.")
    )
    student_dashboard_whatsapp_default_template_name = SelectField(
        _l('Default WhatsApp Template for Student Dashboard'),
        validators=[Optional()],
        description=_l("Select the default message template to use for WhatsApp messages initiated from the Student Dashboard. If 'None' or empty, a hardcoded default will be used.")
    )

    # New fields for reason-specific templates on Action Needed Dashboard
    template_name_for_gap_gt_14 = SelectField(
        _l('Template for Activity Gap > 14 days'),
        validators=[Optional()],
        description=_l("Select template for students inactive for >14 days. If 'None', uses convention: 'action_needed_activity_gap_gt_14'.")
    )
    template_name_for_gap_gt_7 = SelectField(
        _l('Template for Activity Gap > 7 days'),
        validators=[Optional()],
        description=_l("Select template for students inactive for >7 days (and <=14). If 'None', uses convention: 'action_needed_activity_gap_gt_7'.")
    )
    template_name_for_progress_lt_20_percent = SelectField(
        _l('Template for Progress < 20%'),
        validators=[Optional()],
        description=_l("Select template for students with <20% progress. If 'None', uses convention: 'action_needed_progress_lt_20_percent'.")
    )
    template_name_for_status_not_started = SelectField(
        _l('Template for Status "Not Started"'),
        validators=[Optional()],
        description=_l("Select template for students who haven't started. If 'None', uses convention: 'action_needed_status_not_started'.")
    )
    template_name_for_status_inactive = SelectField(
        _l('Template for Status "Inactive"'),
        validators=[Optional()],
        description=_l("Select template for students marked as inactive. If 'None', uses convention: 'action_needed_status_inactive'.")
    )
    # Note: The 'action_needed_general_checkin' template will be primarily managed by
    # the 'action_needed_whatsapp_default_template_name' setting in a later step.

    submit = SubmitField(_l('Save Site Settings'))

    def __init__(self, *args, **kwargs):
        super(SiteSettingsForm, self).__init__(*args, **kwargs)
        # Choices for template selection will be populated in the route handler

# --- Forms for Academic Structure (Phase 2) ---
from wtforms import DateField # For Date fields
import datetime # For default date in CourseEnrollmentForm

class AcademicPeriodForm(FlaskForm):
    name = StringField(_l('Period Name'), validators=[DataRequired(), Length(max=100)])
    school_id = SelectField(_l('School'), coerce=int, validators=[DataRequired()]) # Will be populated in route
    start_date = DateField(_l('Start Date'), validators=[DataRequired()], format='%Y-%m-%d')
    end_date = DateField(_l('End Date'), validators=[DataRequired()], format='%Y-%m-%d')
    parent_id = SelectField(_l('Parent Period (Optional)'), coerce=int, validators=[Optional()]) # For nesting
    submit = SubmitField(_l('Save Academic Period'))

    def validate_end_date(self, field):
        if self.start_date.data and field.data and field.data < self.start_date.data:
            raise ValidationError(_l('End date cannot be earlier than start date.'))

class EducationLevelForm(FlaskForm):
    name = StringField(_l('Level Name'), validators=[DataRequired(), Length(max=100)])
    school_id = SelectField(_l('School'), coerce=int, validators=[DataRequired()])
    level_type_name = StringField(_l('Level Type (e.g., Cycle, Niveau)'), validators=[Optional(), Length(max=100)])
    parent_id = SelectField(_l('Parent Level (Optional)'), coerce=int, validators=[Optional()])
    is_enrollable = BooleanField(_l('Is Directly Enrollable?'))
    submit = SubmitField(_l('Save Education Level'))

class SubjectForm(FlaskForm):
    name = StringField(_l('Subject Name'), validators=[DataRequired(), Length(max=150)])
    school_id = SelectField(_l('School'), coerce=int, validators=[DataRequired()])
    code = StringField(_l('Subject Code (Optional)'), validators=[Optional(), Length(max=50)])
    submit = SubmitField(_l('Save Subject'))

class NewCourseForm(FlaskForm): # Renamed to NewCourseForm to avoid conflict with old AddCourseForm/EditCourseForm
    name = StringField(_l('Course Name'), validators=[DataRequired(), Length(max=255)])
    school_id = SelectField(_l('School'), coerce=int, validators=[DataRequired()])
    academic_period_id = SelectField(_l('Academic Period'), coerce=int, validators=[DataRequired()])
    subject_id = SelectField(_l('Subject'), coerce=int, validators=[DataRequired()])
    education_level_id = SelectField(_l('Education Level (Optional)'), coerce=int, validators=[Optional()])
    teacher_person_id = SelectField(_l('Teacher (Optional)'), coerce=int, validators=[Optional()])
    description = TextAreaField(_l('Description (Optional)'))
    submit = SubmitField(_l('Save Course'))

# --- Form for Course Enrollment (Phase 3) ---

class CourseEnrollmentForm(FlaskForm):
    student_person_id = SelectField(_l('Student'), coerce=int, validators=[DataRequired(message=_l("Please select a student."))])
    course_id = SelectField(_l('Course'), coerce=int, validators=[DataRequired(message=_l("Please select a course."))])
    course_section_id = SelectField(_l('Course Section (Optional)'), coerce=int, validators=[Optional()]) # New field
    enrollment_date = DateField(_l('Enrollment Date'), validators=[DataRequired()], format='%Y-%m-%d', default=lambda: datetime.date.today())
    status = SelectField(_l('Status'),
                         choices=[
                             ('enrolled', _l('Enrolled')),
                             ('withdrawn', _l('Withdrawn')),
                             ('completed', _l('Completed')),
                             ('auditing', _l('Auditing')),
                             ('incomplete', _l('Incomplete')),
                             ('failed', _l('Failed')),
                             ('dropped', _l('Dropped'))
                         ],
                         validators=[DataRequired()])
    final_grade = StringField(_l('Final Grade (Optional)'), validators=[Optional(), Length(max=20)])
    submit = SubmitField(_l('Save Enrollment'))

    def __init__(self, *args, **kwargs):
        super(CourseEnrollmentForm, self).__init__(*args, **kwargs)
        # Student and Course choices will be populated dynamically in the route
        # Example of how they would be set (actual population in routes.py):
        # self.student_person_id.choices = [(p.id, f"{p.first_name} {p.last_name}") for p in Person.query.filter_by(role='student').all()] # Assuming a role property or filter
        # self.course_id.choices = [(c.id, c.name) for c in NewCourse.query.all()]
        if not self.enrollment_date.data:
            self.enrollment_date.data = datetime.date.today()

# --- Forms for Grading System (Phase 5) ---
from wtforms import FieldList, FormField, FloatField, HiddenField, IntegerField # Added IntegerField
from wtforms.validators import DataRequired, Email, EqualTo, Length, Optional, ValidationError, NumberRange # Added NumberRange

class GradeScaleLevelForm(FlaskForm): # Sub-form for GradeScale levels
    # id = HiddenField() # To track existing levels during edit, if needed for easier processing
    label = StringField(_l('Label'), validators=[DataRequired(), Length(max=100)])
    numeric_value = FloatField(_l('Numeric Value (Optional)'), validators=[Optional()])
    min_score_inclusive = FloatField(_l('Min Score (Inclusive, Optional)'), validators=[Optional()])
    max_score_exclusive = FloatField(_l('Max Score (Exclusive, Optional)'), validators=[Optional()])
    is_passing_grade = BooleanField(_l('Is Passing Grade?'), default=True)
    # No submit button here, managed by parent form

    def validate_max_score_exclusive(self, field):
        if field.data is not None and self.min_score_inclusive.data is not None:
            if field.data <= self.min_score_inclusive.data:
                raise ValidationError(_l('Max score must be greater than min score.'))

class GradeScaleForm(FlaskForm):
    name = StringField(_l('Scale Name'), validators=[DataRequired(), Length(max=150)])
    description = TextAreaField(_l('Description (Optional)'))
    scale_type = SelectField(_l('Scale Type'),
                             choices=[
                                 ('letter', _l('Letter (e.g., A, B, C)')),
                                 ('numeric_range', _l('Numeric Range (e.g., 7.5-8.4)')),
                                 ('percentage', _l('Percentage (0-100)')),
                                 ('pass_fail', _l('Pass/Fail')),
                                 ('descriptive', _l('Descriptive (e.g., Excellent, Good)'))
                             ],
                             validators=[DataRequired()])
    school_id = SelectField(_l('School (Optional, for school-specific scale)'), coerce=int, validators=[Optional()])
    # For managing GradeScaleLevels inline
    levels = FieldList(FormField(GradeScaleLevelForm), min_entries=1)
    submit = SubmitField(_l('Save Grade Scale'))

    def __init__(self, *args, **kwargs):
        super(GradeScaleForm, self).__init__(*args, **kwargs)
        # School choices will be populated in the route
        # self.school_id.choices = [(0, _l('System-Wide Scale'))] + [(s.id, s.name) for s in School.query.order_by('name').all()]

class EvaluationTypeForm(FlaskForm):
    name = StringField(_l('Evaluation Type Name'), validators=[DataRequired(), Length(max=100)])
    description = TextAreaField(_l('Description (Optional)'))
    default_weight = FloatField(_l('Default Weight (Optional, e.g., 0.1 for 10%)'), validators=[Optional()]) # MinMax validator could be added
    school_id = SelectField(_l('School (Optional, for school-specific type)'), coerce=int, validators=[Optional()])
    submit = SubmitField(_l('Save Evaluation Type'))

    def __init__(self, *args, **kwargs):
        super(EvaluationTypeForm, self).__init__(*args, **kwargs)
        # School choices will be populated in the route
        # self.school_id.choices = [(0, _l('System-Wide Type'))] + [(s.id, s.name) for s in School.query.order_by('name').all()]

    def validate_default_weight(self, field):
        if field.data is not None:
            if not (0 <= field.data <= 1):
                raise ValidationError(_l('Default weight must be between 0.0 and 1.0 (e.g., 0.2 for 20%).'))

class CourseEvaluationForm(FlaskForm):
    name = StringField(_l('Evaluation Name'), validators=[DataRequired(), Length(max=255)])
    description = TextAreaField(_l('Description (Optional)'))
    evaluation_type_id = SelectField(_l('Evaluation Type'), coerce=int, validators=[DataRequired(message=_l("Please select an evaluation type."))])
    grade_scale_id = SelectField(_l('Grade Scale (Optional)'), coerce=int, validators=[Optional()])
    max_score = FloatField(_l('Max Score (Optional)'), validators=[Optional(), NumberRange(min=0)],
                           description=_l("Maximum possible score if not using a detailed grade scale, or if overriding."))
    due_date = DateField(_l('Due Date (Optional)'), validators=[Optional()], format='%Y-%m-%d') # Changed to DateField for simplicity
    weight_in_course = FloatField(_l('Weight in Course (e.g., 0.25 for 25%)'), validators=[Optional(), NumberRange(min=0, max=1)])
    submit = SubmitField(_l('Save Evaluation'))

    def __init__(self, *args, **kwargs):
        super(CourseEvaluationForm, self).__init__(*args, **kwargs)
        # evaluation_type_id and grade_scale_id choices will be populated in the route
        # Needs to be filtered by school_id of the course, or show system-wide options.
        # self.evaluation_type_id.choices = ...
        # self.grade_scale_id.choices = ...

    def validate_weight_in_course(self, field): # Renamed from validate_default_weight
        if field.data is not None:
            if not (0 <= field.data <= 1): # Check if between 0 and 1
                raise ValidationError(_l('Weight in course must be between 0.0 and 1.0 (e.g., 0.2 for 20%).'))

    # Consider adding a validation that ensures either grade_scale_id or max_score is provided if the other isn't.
    # Or, if grade_scale_id is provided, max_score might become irrelevant or derived.

class StudentGradeEntryForm(FlaskForm): # Sub-form for GradeBookForm
    course_enrollment_id = HiddenField(validators=[DataRequired()]) # To link back to the student enrollment
    # student_name is for display in template, not a submittable field here.
    grade_scale_level_id = SelectField(_l('Grade Level (from Scale)'), coerce=int, validators=[Optional()])
    numeric_score = FloatField(_l('Numeric Score'), validators=[Optional()])
    text_grade = StringField(_l('Text Grade (e.g., Exempt)'), validators=[Optional(), Length(max=255)])
    comments = TextAreaField(_l('Comments (Optional)'), validators=[Optional(), Length(max=1000)])
    # No submit button here, parent form handles submission.

    # Custom validation can be added, e.g., ensure only one of grade_scale_level_id, numeric_score, text_grade is primary.
    # Or, numeric_score must be within CourseEvaluation.max_score if that's set.
    # This would require passing CourseEvaluation context to the form, or doing validation in the route.

class GradeBookForm(FlaskForm):
    grades = FieldList(FormField(StudentGradeEntryForm))
    submit = SubmitField(_l('Save All Grades'))

# --- Forms for Course Sections (Phase 7) ---
from wtforms.fields import TimeField # For start_time, end_time

class CourseSectionForm(FlaskForm):
    section_identifier = StringField(_l('Section Identifier (e.g., A, 001, Morning)'), validators=[DataRequired(), Length(max=50)])
    teacher_person_id = SelectField(_l('Teacher (Optional)'), coerce=int, validators=[Optional()])
    max_capacity = IntegerField(_l('Max Capacity (Optional)'), validators=[Optional(), NumberRange(min=0)])

    meeting_days = StringField(_l('Meeting Days (e.g., Mon,Wed,Fri / MWF / Daily)'), validators=[Optional(), Length(max=100)])
    start_time = TimeField(_l('Start Time (Optional)'), format='%H:%M', validators=[Optional()])
    end_time = TimeField(_l('End Time (Optional)'), format='%H:%M', validators=[Optional()])
    location = StringField(_l('Location (e.g., Room 101, Online)'), validators=[Optional(), Length(max=100)])

    status = SelectField(_l('Status'),
                         choices=[
                             ('active', _l('Active')),
                             ('pending_approval', _l('Pending Approval')),
                             ('full', _l('Full')),
                             ('cancelled', _l('Cancelled')),
                             ('completed', _l('Completed'))
                         ],
                         validators=[DataRequired()], default='active')
    submit = SubmitField(_l('Save Section'))

    # course_id, school_id, academic_period_id will be set programmatically in the route from the parent course.

    def __init__(self, *args, **kwargs):
        super(CourseSectionForm, self).__init__(*args, **kwargs)
        # teacher_person_id choices will be populated in the route,
        # filtered by teachers associated with the course's school.
        # self.teacher_person_id.choices = ...

    def validate_end_time(self, field):
        if field.data and self.start_time.data:
            if field.data <= self.start_time.data:
                raise ValidationError(_l('End time must be after start time.'))

# --- Forms for Attendance (Phase 7) ---
# Potentially an AttendanceForm for individual records or a more complex form for bulk entry.
# To be defined when implementing attendance UI.

class SelectAttendanceCriteriaForm(FlaskForm):
    course_section_id = SelectField(_l('Course Section'), coerce=int, validators=[DataRequired(message=_l("Please select a course section."))])
    attendance_date = DateField(_l('Attendance Date'), validators=[DataRequired()], format='%Y-%m-%d', default=datetime.date.today)
    submit_select = SubmitField(_l('Load Students'))

    def __init__(self, *args, **kwargs):
        super(SelectAttendanceCriteriaForm, self).__init__(*args, **kwargs)
        # course_section_id choices will be populated in the route


class StudentAttendanceEntryForm(FlaskForm):
    """Sub-form for a single student's attendance."""
    student_person_id = HiddenField(validators=[DataRequired()])
    # student_name will be displayed in the template, not a field here
    status = SelectField(_l('Status'), choices=[
        ('present', _l('Present')),
        ('absent', _l('Absent')),
        ('late', _l('Late')),
        ('excused', _l('Excused'))
    ], validators=[DataRequired()])
    remarks = StringField(_l('Remarks'), validators=[Optional(), Length(max=255)])


class BulkAttendanceForm(FlaskForm):
    """Form for marking attendance for multiple students for a specific section and date."""
    course_section_id = HiddenField(validators=[DataRequired()]) # To carry over selected section
    attendance_date = HiddenField(validators=[DataRequired()]) # To carry over selected date
    students_attendance = FieldList(FormField(StudentAttendanceEntryForm))
    submit_save = SubmitField(_l('Save Attendance'))

# --- Forms for Reports (Phase 7 - Detailed Reporting) ---

class StudentReportSelectionForm(FlaskForm):
    student_person_id = SelectField(_l('Select Student'), coerce=int, validators=[DataRequired(message=_l("Please select a student."))])
    academic_period_id = SelectField(_l('Academic Period (Optional)'), coerce=int, validators=[Optional()])
    submit = SubmitField(_l('Generate Report'))

    def __init__(self, *args, **kwargs):
        super(StudentReportSelectionForm, self).__init__(*args, **kwargs)
        # student_person_id choices will be populated in the route
        # academic_period_id choices will be populated in the route

class CoursePerformanceSelectionForm(FlaskForm):
    course_id = SelectField(_l('Select Course'), coerce=int, validators=[DataRequired(message=_l("Please select a course."))])
    academic_period_id = SelectField(_l('Academic Period (Optional - defaults to course\'s period if not set)'), coerce=int, validators=[Optional()])
    course_section_id = SelectField(_l('Course Section (Optional - for specific section)'), coerce=int, validators=[Optional()])
    submit = SubmitField(_l('Generate Report'))

    def __init__(self, *args, **kwargs):
        super(CoursePerformanceSelectionForm, self).__init__(*args, **kwargs)
        # Choices for course_id, academic_period_id, course_section_id will be populated in the route.
        # course_section_id might be dynamically populated based on course_id.
