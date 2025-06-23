from flask import render_template, redirect, url_for, flash, request, current_app as flask_current_app
from flask_login import login_user, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from ..forms import RegistrationForm, LoginForm
from ..models import User, Department
from .. import db # Import db from the main __init__.py
from . import bp # Import bp from the auth __init__.py
from flask_babel import _

@bp.route('/register', methods=['GET', 'POST'])
def register():
    form = RegistrationForm()
    # Populate department choices
    form.department_id.choices = [(d.id, d.name) for d in Department.query.order_by('name').all()]

    if form.validate_on_submit():
        hashed_password = generate_password_hash(form.password.data)
        # Handle optional last_name: use None if empty string, otherwise WTForms provides empty string.
        # The model's last_name is nullable=True, so empty string or None are usually fine.
        # For consistency, let's ensure None if it's truly empty.
        db_last_name = form.last_name.data.strip() if form.last_name.data else None
        new_user = User(
            first_name=form.first_name.data.strip(), # Assuming first_name is DataRequired
            last_name=db_last_name,
            email=form.email.data.strip().lower(),
            password_hash=hashed_password,
            department_id=form.department_id.data,
            role='Student'  # Default role, adjust as needed
        )
        db.session.add(new_user)
        db.session.commit()
        flash(_('Your account has been created! You are now able to log in'), 'success')
        return redirect(url_for('auth.login'))
    return render_template('register.html', title=_('Register'), form=form, current_app=flask_current_app)

@bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('main.index')) # Assuming a main.index route
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        if user and check_password_hash(user.password_hash, form.password.data):
            login_user(user, remember=form.remember_me.data)
            flash(_('Logged in successfully.'), 'success')
            next_page = request.args.get('next')
            return redirect(next_page or url_for('main.index')) # Assuming a main.index route
        else:
            flash(_('Login Unsuccessful. Please check email and password'), 'danger')
    return render_template('login.html', title=_('Login'), form=form, current_app=flask_current_app)

@bp.route('/logout', methods=['GET', 'POST'])
def logout():
    logout_user()
    flash(_('You have been logged out.'), 'success')
    return redirect(url_for('auth.login'))
