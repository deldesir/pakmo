from flask import render_template, redirect, url_for, flash, request, current_app as flask_current_app
from flask_login import login_user, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from .forms import RegistrationForm, LoginForm # Updated form import
from ..models import User, Person
from .. import db
from ..utils.redirects import local_redirect_target
from . import bp
from flask_babel import _

@bp.route('/register', methods=['GET', 'POST'])
def register():
    form = RegistrationForm()
    # Department choices removed as department_id is removed from RegistrationForm

    if form.validate_on_submit():
        try:
            # Create Person
            new_person = Person(
                first_name=form.first_name.data.strip(),
                last_name=form.last_name.data.strip() if form.last_name.data else None,
                email=form.email.data.strip().lower()
                # Other Person fields like gender, birthday can be added later or be optional
            )
            db.session.add(new_person)
            db.session.flush() # To get new_person.id

            # Create User
            hashed_password = generate_password_hash(form.password.data)
            new_user_account = User(
                username=form.username.data.strip(),
                password_hash=hashed_password,
                person_id=new_person.id # Link to the created Person
                # is_active_user is True by default in model
            )
            db.session.add(new_user_account)
            db.session.commit()
            flash(_('Your account has been created! You can now log in.'), 'success') # Updated message
            return redirect(url_for('auth.login'))
        except Exception as e:
            db.session.rollback()
            flash(_('Registration failed. Please try again. Error: %(error)s', error=str(e)), 'danger') # Show generic error
            current_app.logger.error(f"Registration failed: {e}", exc_info=True)


    return render_template('auth/register.html', title=_('Register'), form=form, current_app=flask_current_app) # Assuming template is in auth/

@bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))
    form = LoginForm() # LoginForm now uses username
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data.strip()).first() # Query by username
        if user and check_password_hash(user.password_hash, form.password.data):
            login_user(user, remember=form.remember_me.data)
            flash(_('Logged in successfully.'), 'success')
            next_page = local_redirect_target(request.args.get('next'))
            return redirect(next_page or url_for('main.index'))
        else:
            flash(_('Login Unsuccessful. Please check username and password.'), 'danger') # Updated message
    return render_template('auth/login.html', title=_('Login'), form=form, current_app=flask_current_app) # Assuming template is in auth/

@bp.route('/logout', methods=['GET', 'POST'])
def logout():
    logout_user()
    flash(_('You have been logged out.'), 'success')
    return redirect(url_for('auth.login'))
