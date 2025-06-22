from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField, SelectField, BooleanField # Added BooleanField
from wtforms.validators import DataRequired, Email, EqualTo, Length, Optional # Added Length, Optional
from flask_babel import lazy_gettext as _l

class RegistrationForm(FlaskForm):
    first_name = StringField(_l('First Name'), validators=[DataRequired(), Length(min=1, max=100)])
    last_name = StringField(_l('Last Name'), validators=[Optional(), Length(max=100)])
    email = StringField(_l('Email'), validators=[DataRequired(), Email()])
    password = PasswordField(_l('Password'), validators=[DataRequired(), EqualTo('confirm_password', message=_l('Passwords must match'))])
    confirm_password = PasswordField(_l('Confirm Password'), validators=[DataRequired()])
    department_id = SelectField(_l('Department'), coerce=int, validators=[DataRequired()])
    submit = SubmitField(_l('Register'))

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

class UserImportForm(FlaskForm):
    csv_file = FileField(_l('CSV File'), validators=[FileRequired(), FileAllowed(['csv'], _l('CSV files only!'))]) # FileField etc. from flask_wtf.file
    submit = SubmitField(_l('Import Users'))

class CourseProgressImportForm(FlaskForm):
    course_id = SelectField(_l('Course'), coerce=int, validators=[DataRequired()])
    csv_file = FileField(_l('CSV File'), validators=[FileRequired(), FileAllowed(['csv'], _l('CSV files only!'))])
    submit = SubmitField(_l('Import Course Progress'))
