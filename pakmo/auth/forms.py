from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField, BooleanField
from wtforms.validators import DataRequired, Email, EqualTo, Length, ValidationError, Optional
from flask_babel import lazy_gettext as _l
from ..models import User, Person # Adjusted model import

class RegistrationForm(FlaskForm):
    first_name = StringField(_l('First Name'), validators=[DataRequired(), Length(min=1, max=100)])
    last_name = StringField(_l('Last Name'), validators=[Optional(), Length(max=100)]) # Restored Optional()
    username = StringField(_l('Username'), validators=[DataRequired(), Length(min=3, max=100)])
    email = StringField(_l('Email'), validators=[DataRequired(), Email(), Length(max=255)]) # For Person.email
    password = PasswordField(_l('Password'), validators=[DataRequired(), EqualTo('confirm_password', message=_l('Passwords must match'))])
    confirm_password = PasswordField(_l('Confirm Password'), validators=[DataRequired()])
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
    username = StringField(_l('Username'), validators=[DataRequired()])
    password = PasswordField(_l('Password'), validators=[DataRequired()])
    remember_me = BooleanField(_l('Remember Me'))
    submit = SubmitField(_l('Login'))
