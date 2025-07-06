from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileRequired, FileAllowed
from wtforms import (StringField, PasswordField, SubmitField, SelectField, BooleanField, TextAreaField,
                     DateField, FloatField, HiddenField, IntegerField, FieldList, FormField) # TimeField removed from here
from wtforms.fields import TimeField # Correct import for TimeField
from wtforms.validators import DataRequired, Email, EqualTo, Length, Optional, ValidationError, NumberRange
from flask_babel import lazy_gettext as _l
from ..models import User, Person
import datetime

class AddCourseForm(FlaskForm):
    name = StringField(_l('Course Name'), validators=[DataRequired(), Length(max=150)])
    category = StringField(_l('Category'), validators=[Optional(), Length(max=100)])
    submit = SubmitField(_l('Add Course'))

class EditCourseForm(FlaskForm):
    name = StringField(_l('Course Name'), validators=[DataRequired(), Length(max=150)])
    category = StringField(_l('Category'), validators=[Optional(), Length(max=100)])
    submit = SubmitField(_l('Save Changes'))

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
    organizational_unit_id = SelectField(_l('Organizational Unit'), coerce=int, validators=[Optional()])
    password = PasswordField(_l('Password'), validators=[Optional(), EqualTo('confirm_password', message=_l('Passwords must match.'))])
    confirm_password = PasswordField(_l('Confirm Password'), validators=[Optional()])
    initial_school_id = SelectField(_l('Assign to School (Initial)'), coerce=int, validators=[Optional()])
    initial_role = SelectField(_l('Assign Role (Initial)'),
                               choices=[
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
        self.original_username = original_username
        self.original_email = original_email
        self.is_new_user = is_new_user
        if self.is_new_user:
            self.password.validators = [DataRequired(), EqualTo('confirm_password', message=_l('Passwords must match.'))]
            self.confirm_password.validators = [DataRequired()]
            self.username.validators.append(DataRequired())
            self.email.validators.append(DataRequired())
            self.initial_school_id.validators = [DataRequired(message=_l("Please select a school for the new user."))]
            self.initial_role.validators = [DataRequired(message=_l("Please select a role for the new user."))]
            self.submit.label.text = _l('Add User, Person & School Membership')
        else:
            self.submit.label.text = _l('Save Changes')


    def validate_username(self, username_field):
        username_data = username_field.data.strip()
        if self.is_new_user or (self.original_username and username_data != self.original_username):
            user = User.query.filter_by(username=username_data).first()
            if user:
                raise ValidationError(_l('This username is already taken.'))

    def validate_email(self, email_field):
        email_data = email_field.data.strip().lower()
        if self.is_new_user or (self.original_email and email_data != self.original_email.lower()):
            person = Person.query.filter_by(email=email_data).first()
            if person:
                raise ValidationError(_l('This email address is already registered to a person.'))

class EditContactLogForm(FlaskForm):
    method = StringField(_l('Contact Method'), validators=[Optional(), Length(max=50)])
    reason = StringField(_l('Reason for Contact'), validators=[Optional(), Length(max=255)])
    notes = TextAreaField(_l('Notes'), validators=[Optional(), Length(max=2000)])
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
    submit = SubmitField(_l('Save Site Settings'))

class AcademicPeriodForm(FlaskForm):
    name = StringField(_l('Period Name'), validators=[DataRequired(), Length(max=100)])
    school_id = SelectField(_l('School'), coerce=int, validators=[DataRequired()])
    start_date = DateField(_l('Start Date'), validators=[DataRequired()], format='%Y-%m-%d')
    end_date = DateField(_l('End Date'), validators=[DataRequired()], format='%Y-%m-%d')
    parent_id = SelectField(_l('Parent Period (Optional)'), coerce=int, validators=[Optional()])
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

class NewCourseForm(FlaskForm):
    name = StringField(_l('Course Name'), validators=[DataRequired(), Length(max=255)])
    school_id = SelectField(_l('School'), coerce=int, validators=[DataRequired()])
    academic_period_id = SelectField(_l('Academic Period'), coerce=int, validators=[DataRequired()])
    subject_id = SelectField(_l('Subject'), coerce=int, validators=[DataRequired()])
    education_level_id = SelectField(_l('Education Level (Optional)'), coerce=int, validators=[Optional()])
    teacher_person_id = SelectField(_l('Teacher (Optional)'), coerce=int, validators=[Optional()])
    description = TextAreaField(_l('Description (Optional)'))
    submit = SubmitField(_l('Save Course'))

class CourseEnrollmentForm(FlaskForm):
    student_person_id = SelectField(_l('Student'), coerce=int, validators=[DataRequired(message=_l("Please select a student."))])
    course_id = SelectField(_l('Course'), coerce=int, validators=[DataRequired(message=_l("Please select a course."))])
    course_section_id = SelectField(_l('Course Section (Optional)'), coerce=int, validators=[Optional()])
    enrollment_date = DateField(_l('Enrollment Date'), validators=[DataRequired()], format='%Y-%m-%d')
    status = SelectField(_l('Status'),
                         choices=[('enrolled', _l('Enrolled')), ('withdrawn', _l('Withdrawn')), ('completed', _l('Completed')),
                                  ('auditing', _l('Auditing')), ('incomplete', _l('Incomplete')), ('failed', _l('Failed')),
                                  ('dropped', _l('Dropped'))],
                         validators=[DataRequired()])
    final_grade = StringField(_l('Final Grade (Optional)'), validators=[Optional(), Length(max=20)])
    submit = SubmitField(_l('Save Enrollment'))
    def __init__(self, *args, **kwargs):
        super(CourseEnrollmentForm, self).__init__(*args, **kwargs)
        if not self.enrollment_date.data:
            self.enrollment_date.data = datetime.date.today()

class GradeScaleLevelForm(FlaskForm):
    label = StringField(_l('Label'), validators=[DataRequired(), Length(max=100)])
    numeric_value = FloatField(_l('Numeric Value (Optional)'), validators=[Optional()])
    min_score_inclusive = FloatField(_l('Min Score (Inclusive, Optional)'), validators=[Optional()])
    max_score_exclusive = FloatField(_l('Max Score (Exclusive, Optional)'), validators=[Optional()])
    is_passing_grade = BooleanField(_l('Is Passing Grade?'), default=True)
    def validate_max_score_exclusive(self, field):
        if field.data is not None and self.min_score_inclusive.data is not None:
            if field.data <= self.min_score_inclusive.data:
                raise ValidationError(_l('Max score must be greater than min score.'))

class GradeScaleForm(FlaskForm):
    name = StringField(_l('Scale Name'), validators=[DataRequired(), Length(max=150)])
    description = TextAreaField(_l('Description (Optional)'))
    scale_type = SelectField(_l('Scale Type'),
                             choices=[('letter', _l('Letter (e.g., A, B, C)')), ('numeric_range', _l('Numeric Range (e.g., 7.5-8.4)')),
                                      ('percentage', _l('Percentage (0-100)')), ('pass_fail', _l('Pass/Fail')),
                                      ('descriptive', _l('Descriptive (e.g., Excellent, Good)'))],
                             validators=[DataRequired()])
    school_id = SelectField(_l('School (Optional, for school-specific scale)'), coerce=int, validators=[Optional()])
    levels = FieldList(FormField(GradeScaleLevelForm), min_entries=1)
    submit = SubmitField(_l('Save Grade Scale'))

class EvaluationTypeForm(FlaskForm):
    name = StringField(_l('Evaluation Type Name'), validators=[DataRequired(), Length(max=100)])
    description = TextAreaField(_l('Description (Optional)'))
    default_weight = FloatField(_l('Default Weight (Optional, e.g., 0.1 for 10%)'), validators=[Optional(), NumberRange(min=0, max=1)])
    school_id = SelectField(_l('School (Optional, for school-specific type)'), coerce=int, validators=[Optional()])
    submit = SubmitField(_l('Save Evaluation Type'))
    def validate_default_weight(self, field):
        if field.data is not None and not (0 <= field.data <= 1):
            raise ValidationError(_l('Default weight must be between 0.0 and 1.0 (e.g., 0.2 for 20%).'))

class CourseEvaluationForm(FlaskForm):
    name = StringField(_l('Evaluation Name'), validators=[DataRequired(), Length(max=255)])
    description = TextAreaField(_l('Description (Optional)'))
    evaluation_type_id = SelectField(_l('Evaluation Type'), coerce=int, validators=[DataRequired(message=_l("Please select an evaluation type."))])
    grade_scale_id = SelectField(_l('Grade Scale (Optional)'), coerce=int, validators=[Optional()])
    max_score = FloatField(_l('Max Score (Optional)'), validators=[Optional(), NumberRange(min=0)], description=_l("Maximum possible score..."))
    due_date = DateField(_l('Due Date (Optional)'), validators=[Optional()], format='%Y-%m-%d')
    weight_in_course = FloatField(_l('Weight in Course (e.g., 0.25 for 25%)'), validators=[Optional(), NumberRange(min=0, max=1)])
    submit = SubmitField(_l('Save Evaluation'))
    def validate_weight_in_course(self, field):
        if field.data is not None and not (0 <= field.data <= 1):
            raise ValidationError(_l('Weight in course must be between 0.0 and 1.0.'))

class StudentGradeEntryForm(FlaskForm):
    course_enrollment_id = HiddenField(validators=[DataRequired()])
    grade_scale_level_id = SelectField(_l('Grade Level (from Scale)'), coerce=int, validators=[Optional()])
    numeric_score = FloatField(_l('Numeric Score'), validators=[Optional()])
    text_grade = StringField(_l('Text Grade (e.g., Exempt)'), validators=[Optional(), Length(max=255)])
    comments = TextAreaField(_l('Comments (Optional)'), validators=[Optional(), Length(max=1000)])

class GradeBookForm(FlaskForm):
    grades = FieldList(FormField(StudentGradeEntryForm))
    submit = SubmitField(_l('Save All Grades'))

class CourseSectionForm(FlaskForm):
    section_identifier = StringField(_l('Section Identifier'), validators=[DataRequired(), Length(max=50)])
    teacher_person_id = SelectField(_l('Teacher (Optional)'), coerce=int, validators=[Optional()])
    max_capacity = IntegerField(_l('Max Capacity (Optional)'), validators=[Optional(), NumberRange(min=0)])
    meeting_days = StringField(_l('Meeting Days'), validators=[Optional(), Length(max=100)])
    start_time = TimeField(_l('Start Time (Optional)'), format='%H:%M', validators=[Optional()])
    end_time = TimeField(_l('End Time (Optional)'), format='%H:%M', validators=[Optional()])
    location = StringField(_l('Location'), validators=[Optional(), Length(max=100)])
    status = SelectField(_l('Status'),
                         choices=[('active', _l('Active')), ('pending_approval', _l('Pending Approval')), ('full', _l('Full')),
                                  ('cancelled', _l('Cancelled')), ('completed', _l('Completed'))],
                         validators=[DataRequired()], default='active')
    submit = SubmitField(_l('Save Section'))
    def validate_end_time(self, field):
        if field.data and self.start_time.data and field.data <= self.start_time.data:
            raise ValidationError(_l('End time must be after start time.'))

class SelectAttendanceCriteriaForm(FlaskForm):
    course_section_id = SelectField(_l('Course Section'), coerce=int, validators=[DataRequired(message=_l("Please select a course section."))])
    attendance_date = DateField(_l('Attendance Date'), validators=[DataRequired()], format='%Y-%m-%d', default=datetime.date.today)
    submit_select = SubmitField(_l('Load Students'))

class StudentAttendanceEntryForm(FlaskForm):
    student_person_id = HiddenField(validators=[DataRequired()])
    status = SelectField(_l('Status'), choices=[('present', _l('Present')), ('absent', _l('Absent')),
                                                ('late', _l('Late')), ('excused', _l('Excused'))],
                         validators=[DataRequired()])
    remarks = StringField(_l('Remarks'), validators=[Optional(), Length(max=255)])

class BulkAttendanceForm(FlaskForm):
    course_section_id = HiddenField(validators=[DataRequired()])
    attendance_date = HiddenField(validators=[DataRequired()])
    students_attendance = FieldList(FormField(StudentAttendanceEntryForm))
    submit_save = SubmitField(_l('Save Attendance'))

class StudentReportSelectionForm(FlaskForm):
    student_person_id = SelectField(_l('Select Student'), coerce=int, validators=[DataRequired(message=_l("Please select a student."))])
    academic_period_id = SelectField(_l('Academic Period (Optional)'), coerce=int, validators=[Optional()])
    submit = SubmitField(_l('Generate Report'))

class CoursePerformanceSelectionForm(FlaskForm):
    course_id = SelectField(_l('Select Course'), coerce=int, validators=[DataRequired(message=_l("Please select a course."))])
    academic_period_id = SelectField(_l('Academic Period (Optional - defaults to course\'s period if not set)'), coerce=int, validators=[Optional()])
    course_section_id = SelectField(_l('Course Section (Optional - for specific section)'), coerce=int, validators=[Optional()])
    submit = SubmitField(_l('Generate Report'))
