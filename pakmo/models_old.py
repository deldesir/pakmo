from . import db, login_manager
from flask_login import UserMixin
from sqlalchemy import Column, Integer, String, ForeignKey, Date, DateTime
from sqlalchemy.orm import relationship
from datetime import datetime, date # Added datetime and date imports
from flask_babel import lazy_gettext as _l # For model-level translatable strings

class Department(db.Model):
    __tablename__ = 'department'
    id = Column(Integer, primary_key=True)
    name = Column(String(100), unique=True, nullable=False)
    users = relationship('User', backref='department')

class User(UserMixin, db.Model):
    __tablename__ = 'user'
    id = Column(Integer, primary_key=True)
    # name = Column(String(100), nullable=False) # Commented out old 'name' field
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=True) # Nullable for flexibility
    email = Column(String(100), unique=True, nullable=False)
    password_hash = Column(String(128), nullable=False)
    department_id = Column(Integer, ForeignKey('department.id'), nullable=True) # Changed nullable to True
    role = Column(String(50), nullable=False) # e.g., 'Student', 'Admin'
    phone_number = Column(String(20), nullable=True)
    professional_phone_number = Column(String(20), nullable=True)
    locale = Column(String(10), nullable=True)  # Added locale field
    enrollments = relationship('Enrollment', backref='student', cascade="all, delete-orphan")

    # Flask-Login required properties/methods
    @property
    def is_authenticated(self):
        return True

    @property
    def is_active(self):
        return True

    @property
    def is_anonymous(self):
        return False

    def get_id(self):
        return str(self.id)

    def __repr__(self):
        return f'<User {self.email}>'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

class Course(db.Model):
    __tablename__ = 'course'
    id = Column(Integer, primary_key=True)
    name = Column(String(150), unique=True, nullable=False)
    category = Column(String(100)) # Nullable by default
    activities = relationship('CourseActivity', backref='course')
    enrollments = relationship('Enrollment', backref='course')

class CourseActivity(db.Model):
    __tablename__ = 'course_activity'
    id = Column(Integer, primary_key=True)
    course_id = Column(Integer, ForeignKey('course.id'), nullable=False)
    name = Column(String(150), nullable=False)
    order_index = Column(Integer, nullable=False) # Assuming order_index is mandatory
    completions = relationship('ActivityCompletion', backref='activity')

class Enrollment(db.Model):
    __tablename__ = 'enrollment'
    id = Column(Integer, primary_key=True)
    student_id = Column(Integer, ForeignKey('user.id'), nullable=False)
    course_id = Column(Integer, ForeignKey('course.id'), nullable=False)
    enrollment_date = Column(Date, nullable=False)
    activity_completions = relationship('ActivityCompletion', backref='enrollment')

    @property
    def total_activities(self):
        if self.course and self.course.activities:
            return len(self.course.activities)
        return 0

    @property
    def completed_activities_count(self):
        return len(self.activity_completions)

    @property
    def progress_percentage(self):
        if self.total_activities == 0:
            return 0.0
        return (self.completed_activities_count / self.total_activities) * 100

    @property
    def last_activity_date(self):
        if not self.activity_completions:
            return None
        # Assuming activity_completions is a list-like relationship
        # and completion_date is a datetime object
        # Filter out completions that might have a None date, just in case
        valid_completions = [ac.completion_date for ac in self.activity_completions if ac.completion_date]
        if not valid_completions:
            return None
        latest_completion_datetime = max(valid_completions)
        return latest_completion_datetime.date() # Return only the date part

    @property
    def activity_gap(self):
        last_date = self.last_activity_date
        if last_date is None:
            # If no activities completed, gap could be from enrollment_date
            # For now, task implies gap is from last_activity_date.
            # If we want to consider enrollment date for users with 0 progress:
            # if self.enrollment_date:
            #     delta = date.today() - self.enrollment_date
            #     return delta.days
            return None

        # last_date is already a date object from last_activity_date property
        delta = date.today() - last_date
        return delta.days if delta.days >= 0 else 0 # Return 0 if last_activity_date is in future (data error)

    @property
    def status(self):
        if self.progress_percentage == 100:
            return _l("Completed")

        current_gap = self.activity_gap
        # Consider 'Inactive' if no activity for a long time, regardless of progress,
        # unless just started and 0 progress.
        if current_gap is not None and current_gap > 30:
             # If 0% progress and old enrollment, it's inactive.
             # If some progress but old, also inactive.
            if self.progress_percentage == 0 and self.enrollment_date and (date.today() - self.enrollment_date).days > 7:
                 return _l("Inactive") # Explicitly inactive if old and no progress
            elif self.progress_percentage > 0: # If there's some progress, but last activity was long ago
                 return _l("Inactive")

        if self.progress_percentage == 0:
            # This condition is now for "Just Started" or potentially "Not Started" (if not inactive)
            if self.enrollment_date and (date.today() - self.enrollment_date).days <= 7:
                 return _l("Just Started")
            # If older than 7 days and 0% progress, and not caught by the main 'Inactive' rule above (e.g. gap is None or <=30)
            # it might be "Not Started". For simplicity, the above "Inactive" for old 0% is clearer.
            # If it's not "Just Started" and not "Inactive" (e.g. recent enrollment, 0 progress, no activity yet)
            # it will fall through to "In Progress" or we could add "Not Started".
            # Given the current logic, "In Progress" for 0% recent (but >7 days old) enrollment is fine.
            # Or, if the gap from enrollment is also >30 and 0 progress, it's "Inactive".

        return _l("In Progress") # Default for anything else

class ActivityCompletion(db.Model):
    __tablename__ = 'activity_completion'
    id = Column(Integer, primary_key=True)
    enrollment_id = Column(Integer, ForeignKey('enrollment.id'), nullable=False)
    activity_id = Column(Integer, ForeignKey('course_activity.id'), nullable=False)
    completion_date = Column(DateTime, nullable=False)


class ContactLog(db.Model):
    __tablename__ = 'contact_log'
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    contacted_by_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False) # Admin/teacher who made contact
    course_id = db.Column(db.Integer, db.ForeignKey('course.id'), nullable=True) # Optional course context
    contact_date = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    method = db.Column(db.String(50), nullable=True)  # e.g., "WhatsApp", "Email", "Call"
    reason = db.Column(db.String(255), nullable=True) # e.g., "Activity Gap", "Low Progress"
    notes = db.Column(db.Text, nullable=True)

    # Relationships
    student = db.relationship('User', foreign_keys=[student_id],
                              backref=db.backref('contact_logs_received',
                                                 lazy='dynamic',
                                                 cascade="all, delete-orphan"))
    contacted_by = db.relationship('User', foreign_keys=[contacted_by_id],
                                   backref=db.backref('contact_logs_made',
                                                      lazy='dynamic')) # No cascade for logs made by user for now
    course = db.relationship('Course', backref=db.backref('contact_logs', lazy='dynamic'))

    def __repr__(self):
        return f'<ContactLog {self.id} for student {self.student_id} on {self.contact_date}>'

class MessageTemplate(db.Model):
    __tablename__ = 'message_template'
    id = Column(Integer, primary_key=True)
    name = Column(String(100), unique=True, nullable=False, index=True) # e.g., "action_needed_whatsapp"
    template_text = Column(db.Text, nullable=False) # Using db.Text for potentially longer templates
    description = Column(db.Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f'<MessageTemplate {self.name}>'

class SiteSetting(db.Model):
    __tablename__ = 'site_setting'
    id = Column(Integer, primary_key=True)
    key = Column(String(100), unique=True, nullable=False, index=True)
    value = Column(db.Text, nullable=True) # Store various types of settings, e.g., template names, booleans as strings
    description = Column(db.Text, nullable=True) # Optional description of the setting
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f'<SiteSetting {self.key}>'
