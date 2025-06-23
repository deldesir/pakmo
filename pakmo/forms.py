from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField, SelectField, BooleanField # Added BooleanField
from wtforms.validators import DataRequired, Email, EqualTo, Length, Optional, ValidationError # Added Length, Optional, ValidationError
from flask_babel import lazy_gettext as _l
from .models import User # Import User model for validation

class RegistrationForm(FlaskForm):
    first_name = StringField(_l('First Name'), validators=[DataRequired(), Length(min=1, max=100)])
    last_name = StringField(_l('Last Name'), validators=[Optional(), Length(max=100)])
    email = StringField(_l('Email'), validators=[DataRequired(), Email()])
    password = PasswordField(_l('Password'), validators=[DataRequired(), EqualTo('confirm_password', message=_l('Passwords must match'))])
    confirm_password = PasswordField(_l('Confirm Password'), validators=[DataRequired()])
    department_id = SelectField(_l('Department'), coerce=int, validators=[DataRequired()])
    submit = SubmitField(_l('Register'))

    def validate_email(self, email):
        user = User.query.filter_by(email=email.data.strip().lower()).first()
        if user:
            raise ValidationError(_l('Email already exists. Please choose a different one.'))

class LoginForm(FlaskForm):
    email = StringField(_l('Email'), validators=[DataRequired(), Email()])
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

class UserUpdateForm(FlaskForm): # Renamed form
    csv_file = FileField(_l('CSV File'), validators=[FileRequired(), FileAllowed(['csv'], _l('CSV files only!'))])
    submit = SubmitField(_l('Update Users from CSV')) # Updated submit label

class CourseProgressImportForm(FlaskForm):
    course_id = SelectField(_l('Course'), coerce=int, validators=[DataRequired()])
    csv_file = FileField(_l('CSV File'), validators=[FileRequired(), FileAllowed(['csv'], _l('CSV files only!'))])
    submit = SubmitField(_l('Import Course Progress'))

class EditUserForm(FlaskForm):
    first_name = StringField(_l('First Name'), validators=[DataRequired(), Length(min=1, max=100)])
    last_name = StringField(_l('Last Name'), validators=[Optional(), Length(max=100)])
    email = StringField(_l('Email'), validators=[DataRequired(), Email()])
    phone_number = StringField(_l('Phone Number'), validators=[Optional(), Length(max=20)])
    professional_phone_number = StringField(_l('Professional Phone Number'), validators=[Optional(), Length(max=20)])
    department_id = SelectField(_l('Department'), coerce=int, validators=[Optional()]) # Optional, as User.department_id is nullable
    role = StringField(_l('Role'), validators=[DataRequired(), Length(max=50)]) # User.role is not nullable
    submit = SubmitField(_l('Save Changes'))

    def __init__(self, original_email, *args, **kwargs):
        super(EditUserForm, self).__init__(*args, **kwargs)
        self.original_email = original_email

    def validate_email(self, email):
        if email.data.strip().lower() != self.original_email.lower():
            user = User.query.filter_by(email=email.data.strip().lower()).first()
            if user:
                raise ValidationError(_l('This email address is already registered to another user.'))
