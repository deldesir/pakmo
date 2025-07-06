# This file will make the models available under the pakmo.models namespace
# e.g., from pakmo.models import User

# Import db and login_manager from the main app package
from .. import db, login_manager
from flask_login import UserMixin # Keep UserMixin accessible if needed directly from models module

# Import all models from the submodules
from .organizational import School, Department, City, SchoolSetting, OrganizationalUnit, SiteSetting
from .user_access import Person, User, Role, UserRole, Permission, RolePermission, SchoolMembership, StudentGuardianRelationship
from .academic import AcademicPeriod, EducationLevel, Subject, Course, CourseSection
from .enrollment import CourseEnrollment, Attendance
from .grading import GradeScale, GradeScaleLevel, EvaluationType, CourseEvaluation, StudentGrade
from .communication import ContactLog, MessageTemplate

# User loader function for Flask-Login
@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Define __all__ for explicit public API of the models package (optional but good practice)
__all__ = [
    'School', 'Department', 'City', 'SchoolSetting', 'OrganizationalUnit', 'SiteSetting',
    'Person', 'User', 'Role', 'UserRole', 'Permission', 'RolePermission', 'SchoolMembership', 'StudentGuardianRelationship',
    'AcademicPeriod', 'EducationLevel', 'Subject', 'Course', 'CourseSection',
    'CourseEnrollment', 'Attendance',
    'GradeScale', 'GradeScaleLevel', 'EvaluationType', 'CourseEvaluation', 'StudentGrade',
    'ContactLog', 'MessageTemplate',
    'load_user',
    'db', # Exposing db might be useful for scripts or direct queries, though usually accessed from app context
    'UserMixin' # Exposing UserMixin if models elsewhere might use it
]
