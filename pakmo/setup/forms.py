from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField
from wtforms.validators import DataRequired, Email, EqualTo, Length, ValidationError
from pakmo.models import User, Person

class AdminSetupForm(FlaskForm):
    username = StringField('Username',
                           validators=[DataRequired(),
                                       Length(min=4, max=100, message="Username must be between 4 and 100 characters.")])
    email = StringField('Email',
                        validators=[DataRequired(),
                                    Email(message="Invalid email address."),
                                    Length(max=255)])
    password = PasswordField('Password',
                             validators=[DataRequired(),
                                         Length(min=8, message="Password must be at least 8 characters long.")])
    confirm_password = PasswordField('Confirm Password',
                                     validators=[DataRequired(),
                                                 EqualTo('password', message='Passwords must match.')])
    submit = SubmitField('Create Admin Account')

    def validate_username(self, username):
        user = User.query.filter_by(username=username.data.strip()).first()
        if user:
            raise ValidationError('That username is already taken. Please choose a different one.')

    def validate_email(self, email):
        # Ensure email is not already associated with another Person, as Person.email is unique
        person = Person.query.filter_by(email=email.data.strip().lower()).first()
        if person:
            raise ValidationError('That email address is already registered. Please use a different one.')
